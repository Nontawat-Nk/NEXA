from __future__ import annotations

from app.ml.math_utils import clamp, sigmoid
from app.ml.models.base import BaseProbabilisticModel
from app.ml.types import FeatureImportance


class LogisticRegressionClassifier(BaseProbabilisticModel):
    model_kind = "logistic_regression"

    def __init__(
        self,
        *,
        model_name: str = "logistic_regression",
        learning_rate: float = 0.05,
        epochs: int = 300,
        l2_penalty: float = 0.001,
    ) -> None:
        super().__init__(model_name=model_name)
        self.learning_rate = learning_rate
        self.epochs = epochs
        self.l2_penalty = l2_penalty
        self.weights: list[float] = []
        self.bias = 0.0

    def fit(self, rows: list[list[float]], labels: list[int]) -> None:
        if not rows:
            self.weights = []
            self.bias = 0.0
            return
        self._capture_feature_statistics(rows)
        normalized = [self._normalize_row(row) for row in rows]
        feature_count = len(normalized[0])
        self.weights = [0.0 for _ in range(feature_count)]
        self.bias = 0.0
        sample_count = len(normalized)

        for _ in range(self.epochs):
            gradients = [0.0 for _ in range(feature_count)]
            bias_gradient = 0.0
            for row, label in zip(normalized, labels):
                score = self.bias + sum(weight * value for weight, value in zip(self.weights, row))
                probability = sigmoid(score)
                error = probability - label
                for index, value in enumerate(row):
                    gradients[index] += error * value
                bias_gradient += error
            for index in range(feature_count):
                penalty = self.l2_penalty * self.weights[index]
                self.weights[index] -= self.learning_rate * ((gradients[index] / sample_count) + penalty)
            self.bias -= self.learning_rate * (bias_gradient / sample_count)

    def predict_probabilities(self, rows: list[list[float]]) -> list[float]:
        if not rows:
            return []
        normalized = [self._normalize_row(row) for row in rows]
        probabilities: list[float] = []
        for row in normalized:
            score = self.bias + sum(weight * value for weight, value in zip(self.weights, row))
            probabilities.append(clamp(sigmoid(score), 0.0, 1.0))
        return probabilities

    def feature_importances(self, feature_names: list[str]) -> list[FeatureImportance]:
        ranked = [FeatureImportance(name=name, importance=abs(weight)) for name, weight in zip(feature_names, self.weights)]
        return sorted(ranked, key=lambda item: item.importance, reverse=True)

    def _normalize_row(self, row: list[float]) -> list[float]:
        if not self._feature_means:
            return list(row)
        return [(value - mean) / std for value, mean, std in zip(row, self._feature_means, self._feature_stds)]

    def to_state(self) -> dict[str, object]:
        return {
            "model_kind": self.model_kind,
            "model_name": self.model_name,
            "learning_rate": self.learning_rate,
            "epochs": self.epochs,
            "l2_penalty": self.l2_penalty,
            "weights": self.weights,
            "bias": self.bias,
            "feature_means": self._feature_means,
            "feature_stds": self._feature_stds,
        }

    @classmethod
    def from_state(cls, *, model_name: str, state: dict[str, object]) -> LogisticRegressionClassifier:
        model = cls(
            model_name=model_name,
            learning_rate=float(state["learning_rate"]),
            epochs=int(state["epochs"]),
            l2_penalty=float(state["l2_penalty"]),
        )
        model.weights = [float(value) for value in state["weights"]]
        model.bias = float(state["bias"])
        model._feature_means = [float(value) for value in state.get("feature_means", [])]
        model._feature_stds = [float(value) for value in state.get("feature_stds", [])]
        return model
