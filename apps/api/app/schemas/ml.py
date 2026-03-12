from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ModelMetricResponse(BaseModel):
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


class FeatureImportanceResponse(BaseModel):
    name: str
    importance: float


class WalkForwardMetricResponse(BaseModel):
    window_id: str
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime
    metrics: ModelMetricResponse


class ModelSummaryResponse(BaseModel):
    artifact_name: str
    run_name: str
    trained_at: datetime
    default_model_name: str
    model_name: str
    model_kind: str
    threshold: float
    feature_names: list[str]
    label_horizon_bars: int
    positive_return_threshold_bps: float
    train_metrics: ModelMetricResponse
    validation_metrics: ModelMetricResponse
    test_metrics: ModelMetricResponse
    walk_forward: list[WalkForwardMetricResponse]
    feature_importances: list[FeatureImportanceResponse]


class StrategyPredictionResponse(BaseModel):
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
