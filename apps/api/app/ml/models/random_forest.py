from __future__ import annotations

import math
import random
from dataclasses import dataclass

from app.ml.math_utils import clamp
from app.ml.models.base import BaseProbabilisticModel
from app.ml.types import FeatureImportance


@dataclass(frozen=True)
class DecisionStump:
    feature_index: int
    threshold: float
    left_probability: float
    right_probability: float
    gain: float

    def predict_probability(self, row: list[float]) -> float:
        if row[self.feature_index] <= self.threshold:
            return self.left_probability
        return self.right_probability


class RandomForestClassifier(BaseProbabilisticModel):
    model_kind = "random_forest"

    def __init__(
        self,
        *,
        model_name: str = "random_forest",
        n_estimators: int = 25,
        max_features: int | None = None,
        random_seed: int = 7,
    ) -> None:
        super().__init__(model_name=model_name)
        self.n_estimators = n_estimators
        self.max_features = max_features
        self.random_seed = random_seed
        self.stumps: list[DecisionStump] = []
        self.base_probability = 0.5

    def fit(self, rows: list[list[float]], labels: list[int]) -> None:
        if not rows:
            self.stumps = []
            self.base_probability = 0.5
            return
        self._capture_feature_statistics(rows)
        sample_count = len(rows)
        feature_count = len(rows[0])
        self.base_probability = sum(labels) / sample_count
        rng = random.Random(self.random_seed)
        features_per_stump = self.max_features or max(1, int(math.sqrt(feature_count)))
        self.stumps = []
        for _ in range(self.n_estimators):
            indices = [rng.randrange(sample_count) for _ in range(sample_count)]
            sample_rows = [rows[index] for index in indices]
            sample_labels = [labels[index] for index in indices]
            candidate_features = sorted(rng.sample(range(feature_count), k=min(features_per_stump, feature_count)))
            stump = _fit_classifier_stump(sample_rows, sample_labels, candidate_features)
            if stump is not None:
                self.stumps.append(stump)

    def predict_probabilities(self, rows: list[list[float]]) -> list[float]:
        if not rows:
            return []
        if not self.stumps:
            return [self.base_probability for _ in rows]
        probabilities: list[float] = []
        for row in rows:
            estimate = sum(stump.predict_probability(row) for stump in self.stumps) / len(self.stumps)
            probabilities.append(clamp(estimate, 0.0, 1.0))
        return probabilities

    def feature_importances(self, feature_names: list[str]) -> list[FeatureImportance]:
        totals = {name: 0.0 for name in feature_names}
        for stump in self.stumps:
            totals[feature_names[stump.feature_index]] += stump.gain
        ranked = [FeatureImportance(name=name, importance=value) for name, value in totals.items()]
        return sorted(ranked, key=lambda item: item.importance, reverse=True)

    def to_state(self) -> dict[str, object]:
        return {
            "model_kind": self.model_kind,
            "model_name": self.model_name,
            "n_estimators": self.n_estimators,
            "max_features": self.max_features,
            "random_seed": self.random_seed,
            "base_probability": self.base_probability,
            "feature_means": self._feature_means,
            "feature_stds": self._feature_stds,
            "stumps": [
                {
                    "feature_index": stump.feature_index,
                    "threshold": stump.threshold,
                    "left_probability": stump.left_probability,
                    "right_probability": stump.right_probability,
                    "gain": stump.gain,
                }
                for stump in self.stumps
            ],
        }

    @classmethod
    def from_state(cls, *, model_name: str, state: dict[str, object]) -> RandomForestClassifier:
        model = cls(
            model_name=model_name,
            n_estimators=int(state["n_estimators"]),
            max_features=int(state["max_features"]) if state["max_features"] is not None else None,
            random_seed=int(state["random_seed"]),
        )
        model.base_probability = float(state["base_probability"])
        model._feature_means = [float(value) for value in state.get("feature_means", [])]
        model._feature_stds = [float(value) for value in state.get("feature_stds", [])]
        model.stumps = [
            DecisionStump(
                feature_index=int(item["feature_index"]),
                threshold=float(item["threshold"]),
                left_probability=float(item["left_probability"]),
                right_probability=float(item["right_probability"]),
                gain=float(item["gain"]),
            )
            for item in state.get("stumps", [])
        ]
        return model


def _fit_classifier_stump(rows: list[list[float]], labels: list[int], feature_indices: list[int]) -> DecisionStump | None:
    if not rows or not labels:
        return None
    parent_gini = _gini(labels)
    best_gain = 0.0
    best_stump: DecisionStump | None = None
    for feature_index in feature_indices:
        thresholds = _candidate_thresholds(rows, feature_index)
        for threshold in thresholds:
            left_labels = [label for row, label in zip(rows, labels) if row[feature_index] <= threshold]
            right_labels = [label for row, label in zip(rows, labels) if row[feature_index] > threshold]
            if not left_labels or not right_labels:
                continue
            weighted_gini = (
                (len(left_labels) / len(labels)) * _gini(left_labels)
                + (len(right_labels) / len(labels)) * _gini(right_labels)
            )
            gain = parent_gini - weighted_gini
            if gain > best_gain:
                best_gain = gain
                best_stump = DecisionStump(
                    feature_index=feature_index,
                    threshold=threshold,
                    left_probability=sum(left_labels) / len(left_labels),
                    right_probability=sum(right_labels) / len(right_labels),
                    gain=gain,
                )
    return best_stump


def _candidate_thresholds(rows: list[list[float]], feature_index: int) -> list[float]:
    values = sorted({row[feature_index] for row in rows})
    if len(values) <= 1:
        return values
    return [(left + right) / 2.0 for left, right in zip(values, values[1:])]


def _gini(labels: list[int]) -> float:
    if not labels:
        return 0.0
    probability = sum(labels) / len(labels)
    return 1.0 - (probability ** 2) - ((1.0 - probability) ** 2)
