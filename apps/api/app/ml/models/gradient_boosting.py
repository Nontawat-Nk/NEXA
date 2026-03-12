from __future__ import annotations

from dataclasses import dataclass

from app.ml.math_utils import clamp, safe_log, sigmoid
from app.ml.models.base import BaseProbabilisticModel
from app.ml.types import FeatureImportance


@dataclass(frozen=True)
class RegressionStump:
    feature_index: int
    threshold: float
    left_value: float
    right_value: float
    gain: float

    def predict(self, row: list[float]) -> float:
        if row[self.feature_index] <= self.threshold:
            return self.left_value
        return self.right_value


class GradientBoostingClassifier(BaseProbabilisticModel):
    model_kind = "gradient_boosting"

    def __init__(
        self,
        *,
        model_name: str = "gradient_boosting",
        n_estimators: int = 30,
        learning_rate: float = 0.15,
    ) -> None:
        super().__init__(model_name=model_name)
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.base_score = 0.0
        self.stumps: list[RegressionStump] = []

    def fit(self, rows: list[list[float]], labels: list[int]) -> None:
        if not rows:
            self.base_score = 0.0
            self.stumps = []
            return
        self._capture_feature_statistics(rows)
        positive_rate = clamp(sum(labels) / len(labels), 1e-6, 1.0 - 1e-6)
        self.base_score = safe_log(positive_rate / (1.0 - positive_rate))
        current_scores = [self.base_score for _ in rows]
        self.stumps = []
        for _ in range(self.n_estimators):
            residuals = [label - sigmoid(score) for label, score in zip(labels, current_scores)]
            stump = _fit_regression_stump(rows, residuals)
            if stump is None:
                continue
            self.stumps.append(stump)
            for index, row in enumerate(rows):
                current_scores[index] += self.learning_rate * stump.predict(row)

    def predict_probabilities(self, rows: list[list[float]]) -> list[float]:
        probabilities: list[float] = []
        for row in rows:
            score = self.base_score
            for stump in self.stumps:
                score += self.learning_rate * stump.predict(row)
            probabilities.append(clamp(sigmoid(score), 0.0, 1.0))
        return probabilities

    def feature_importances(self, feature_names: list[str]) -> list[FeatureImportance]:
        totals = {name: 0.0 for name in feature_names}
        for stump in self.stumps:
            totals[feature_names[stump.feature_index]] += abs(stump.gain)
        ranked = [FeatureImportance(name=name, importance=value) for name, value in totals.items()]
        return sorted(ranked, key=lambda item: item.importance, reverse=True)

    def to_state(self) -> dict[str, object]:
        return {
            "model_kind": self.model_kind,
            "model_name": self.model_name,
            "n_estimators": self.n_estimators,
            "learning_rate": self.learning_rate,
            "base_score": self.base_score,
            "feature_means": self._feature_means,
            "feature_stds": self._feature_stds,
            "stumps": [
                {
                    "feature_index": stump.feature_index,
                    "threshold": stump.threshold,
                    "left_value": stump.left_value,
                    "right_value": stump.right_value,
                    "gain": stump.gain,
                }
                for stump in self.stumps
            ],
        }

    @classmethod
    def from_state(cls, *, model_name: str, state: dict[str, object]) -> GradientBoostingClassifier:
        model = cls(
            model_name=model_name,
            n_estimators=int(state["n_estimators"]),
            learning_rate=float(state["learning_rate"]),
        )
        model.base_score = float(state["base_score"])
        model._feature_means = [float(value) for value in state.get("feature_means", [])]
        model._feature_stds = [float(value) for value in state.get("feature_stds", [])]
        model.stumps = [
            RegressionStump(
                feature_index=int(item["feature_index"]),
                threshold=float(item["threshold"]),
                left_value=float(item["left_value"]),
                right_value=float(item["right_value"]),
                gain=float(item["gain"]),
            )
            for item in state.get("stumps", [])
        ]
        return model


def _fit_regression_stump(rows: list[list[float]], targets: list[float]) -> RegressionStump | None:
    if not rows or not targets:
        return None
    feature_count = len(rows[0])
    parent_error = _squared_error(targets)
    best_gain = 0.0
    best_stump: RegressionStump | None = None
    for feature_index in range(feature_count):
        thresholds = _candidate_thresholds(rows, feature_index)
        for threshold in thresholds:
            left_targets = [target for row, target in zip(rows, targets) if row[feature_index] <= threshold]
            right_targets = [target for row, target in zip(rows, targets) if row[feature_index] > threshold]
            if not left_targets or not right_targets:
                continue
            left_mean = sum(left_targets) / len(left_targets)
            right_mean = sum(right_targets) / len(right_targets)
            child_error = _squared_error(left_targets, left_mean) + _squared_error(right_targets, right_mean)
            gain = parent_error - child_error
            if gain > best_gain:
                best_gain = gain
                best_stump = RegressionStump(
                    feature_index=feature_index,
                    threshold=threshold,
                    left_value=left_mean,
                    right_value=right_mean,
                    gain=gain,
                )
    return best_stump


def _candidate_thresholds(rows: list[list[float]], feature_index: int) -> list[float]:
    values = sorted({row[feature_index] for row in rows})
    if len(values) <= 1:
        return values
    return [(left + right) / 2.0 for left, right in zip(values, values[1:])]


def _squared_error(values: list[float], mean_value: float | None = None) -> float:
    if not values:
        return 0.0
    average = (sum(values) / len(values)) if mean_value is None else mean_value
    return sum((value - average) ** 2 for value in values)
