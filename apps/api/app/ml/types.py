from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

from app.trading.types import MarketType, SignalDirection, StrategyName


@dataclass(frozen=True)
class MlExample:
    strategy: StrategyName
    symbol: str
    market_type: MarketType
    interval: str
    regime: str
    direction: SignalDirection
    as_of_time: datetime
    entry_time: datetime
    exit_time: datetime
    feature_version: str
    signal_version: str
    target_label: int
    target_return_bps: float
    feature_values: dict[str, float]


@dataclass(frozen=True)
class MlDataset:
    feature_names: list[str]
    examples: list[MlExample]

    @property
    def rows(self) -> list[list[float]]:
        return [[example.feature_values[name] for name in self.feature_names] for example in self.examples]

    @property
    def labels(self) -> list[int]:
        return [example.target_label for example in self.examples]

    @property
    def target_returns_bps(self) -> list[float]:
        return [example.target_return_bps for example in self.examples]

    def slice(self, start: int, end: int) -> MlDataset:
        return MlDataset(feature_names=list(self.feature_names), examples=self.examples[start:end])


@dataclass(frozen=True)
class BinaryClassificationMetrics:
    samples: int
    positives: int
    positive_rate: float
    accuracy: float
    precision: float
    recall: float
    f1: float
    log_loss: float
    brier_score: float
    average_target_return_bps: float


@dataclass(frozen=True)
class WalkForwardMetrics:
    window_id: str
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    metrics: BinaryClassificationMetrics


@dataclass(frozen=True)
class FeatureImportance:
    name: str
    importance: float


@dataclass(frozen=True)
class TrainedModelReport:
    model_name: str
    threshold: float
    train_metrics: BinaryClassificationMetrics
    validation_metrics: BinaryClassificationMetrics
    test_metrics: BinaryClassificationMetrics
    walk_forward: list[WalkForwardMetrics]
    feature_importances: list[FeatureImportance]


@dataclass(frozen=True)
class TrainingRunReport:
    run_name: str
    artifact_name: str
    trained_at: datetime
    feature_names: list[str]
    label_horizon_bars: int
    positive_return_threshold_bps: float
    models: list[TrainedModelReport]


@dataclass(frozen=True)
class PredictionResult:
    artifact_name: str
    model_name: str
    signal_id: int
    strategy: str
    symbol: str
    market_type: str
    interval: str
    direction: str
    regime: str
    as_of_time: datetime
    probability: float
    threshold: float
    filter_passed: bool


@dataclass(frozen=True)
class PersistedModelArtifact:
    artifact_name: str
    run_name: str
    trained_at: datetime
    model_name: str
    model_kind: str
    threshold: float
    feature_names: list[str]
    label_horizon_bars: int
    positive_return_threshold_bps: float
    training_feature_means: dict[str, float]
    training_feature_stds: dict[str, float]
    train_metrics: BinaryClassificationMetrics
    validation_metrics: BinaryClassificationMetrics
    test_metrics: BinaryClassificationMetrics
    walk_forward: list[WalkForwardMetrics]
    feature_importances: list[FeatureImportance]
    model_state: dict[str, object]


@dataclass(frozen=True)
class ArtifactManifest:
    artifact_name: str
    run_name: str
    trained_at: datetime
    default_model_name: str
    feature_names: list[str]
    label_horizon_bars: int
    positive_return_threshold_bps: float
    models: list[TrainedModelReport]


class ProbabilisticModel(Protocol):
    model_kind: str
    model_name: str

    def fit(self, rows: list[list[float]], labels: list[int]) -> None:
        ...

    def predict_probabilities(self, rows: list[list[float]]) -> list[float]:
        ...

    def feature_importances(self, feature_names: list[str]) -> list[FeatureImportance]:
        ...

    def feature_statistics(self, feature_names: list[str]) -> tuple[dict[str, float], dict[str, float]]:
        ...

    def to_state(self) -> dict[str, object]:
        ...


@dataclass(frozen=True)
class DataSplit:
    train: MlDataset
    validation: MlDataset
    test: MlDataset


@dataclass(frozen=True)
class TrainingBundle:
    manifest: ArtifactManifest
    models: list[PersistedModelArtifact] = field(default_factory=list)
