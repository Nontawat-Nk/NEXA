from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.ml.inference import MlInferenceService
from app.schemas.ml import (
    FeatureImportanceResponse,
    ModelMetricResponse,
    ModelSummaryResponse,
    StrategyPredictionResponse,
    WalkForwardMetricResponse,
)
from app.trading.types import StrategyName


def build_latest_predictions_response(
    session: Session,
    settings: Settings,
    *,
    artifact_name: str,
    model_name: str | None,
    limit: int,
    strategy: StrategyName | None,
    symbol: str | None,
) -> list[StrategyPredictionResponse]:
    service = MlInferenceService(session, settings)
    try:
        rows = service.score_latest_signals(
            artifact_name=artifact_name,
            model_name=model_name,
            limit=limit,
            strategy=strategy,
            symbol=symbol,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return [
        StrategyPredictionResponse(
            artifact_name=item.artifact_name,
            model_name=item.model_name,
            signal_id=item.signal_id,
            strategy=item.strategy,
            symbol=item.symbol,
            market_type=item.market_type,
            interval=item.interval,
            direction=item.direction,
            regime=item.regime,
            as_of_time=item.as_of_time,
            probability=item.probability,
            threshold=item.threshold,
            filter_passed=item.filter_passed,
        )
        for item in rows
    ]


def build_model_summary_response(
    session: Session,
    settings: Settings,
    *,
    artifact_name: str,
    model_name: str | None,
) -> ModelSummaryResponse:
    service = MlInferenceService(session, settings)
    try:
        manifest, artifact = service.load_model_summary(
            artifact_name=artifact_name,
            model_name=model_name,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ModelSummaryResponse(
        artifact_name=manifest.artifact_name,
        run_name=manifest.run_name,
        trained_at=manifest.trained_at,
        default_model_name=manifest.default_model_name,
        model_name=artifact.model_name,
        model_kind=artifact.model_kind,
        threshold=artifact.threshold,
        feature_names=artifact.feature_names,
        label_horizon_bars=artifact.label_horizon_bars,
        positive_return_threshold_bps=artifact.positive_return_threshold_bps,
        train_metrics=_to_metric_response(artifact.train_metrics),
        validation_metrics=_to_metric_response(artifact.validation_metrics),
        test_metrics=_to_metric_response(artifact.test_metrics),
        walk_forward=[
            WalkForwardMetricResponse(
                window_id=item.window_id,
                train_start=item.train_start,
                train_end=item.train_end,
                test_start=item.test_start,
                test_end=item.test_end,
                metrics=_to_metric_response(item.metrics),
            )
            for item in artifact.walk_forward
        ],
        feature_importances=[
            FeatureImportanceResponse(name=item.name, importance=item.importance)
            for item in artifact.feature_importances
        ],
    )


def _to_metric_response(item) -> ModelMetricResponse:
    return ModelMetricResponse(
        samples=item.samples,
        positives=item.positives,
        positive_rate=item.positive_rate,
        accuracy=item.accuracy,
        precision=item.precision,
        recall=item.recall,
        f1=item.f1,
        log_loss=item.log_loss,
        brier_score=item.brier_score,
        average_target_return_bps=item.average_target_return_bps,
    )
