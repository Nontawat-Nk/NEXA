from __future__ import annotations

from abc import ABC, abstractmethod

from app.ml.math_utils import standard_deviation
from app.ml.types import FeatureImportance


class BaseProbabilisticModel(ABC):
    model_kind: str

    def __init__(self, *, model_name: str) -> None:
        self.model_name = model_name
        self._feature_means: list[float] = []
        self._feature_stds: list[float] = []

    def feature_statistics(self, feature_names: list[str]) -> tuple[dict[str, float], dict[str, float]]:
        means = {
            name: self._feature_means[index] if index < len(self._feature_means) else 0.0
            for index, name in enumerate(feature_names)
        }
        stds = {
            name: self._feature_stds[index] if index < len(self._feature_stds) else 1.0
            for index, name in enumerate(feature_names)
        }
        return means, stds

    def _capture_feature_statistics(self, rows: list[list[float]]) -> None:
        if not rows:
            self._feature_means = []
            self._feature_stds = []
            return
        columns = list(zip(*rows))
        self._feature_means = [sum(column) / len(column) for column in columns]
        self._feature_stds = [standard_deviation(list(column), mean_value=mean_value) or 1.0 for column, mean_value in zip(columns, self._feature_means)]

    @abstractmethod
    def fit(self, rows: list[list[float]], labels: list[int]) -> None:
        raise NotImplementedError

    @abstractmethod
    def predict_probabilities(self, rows: list[list[float]]) -> list[float]:
        raise NotImplementedError

    @abstractmethod
    def feature_importances(self, feature_names: list[str]) -> list[FeatureImportance]:
        raise NotImplementedError

    @abstractmethod
    def to_state(self) -> dict[str, object]:
        raise NotImplementedError
