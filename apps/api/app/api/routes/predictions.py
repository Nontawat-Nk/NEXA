from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.ml import ModelSummaryResponse, StrategyPredictionResponse
from app.services.ml_service import build_latest_predictions_response, build_model_summary_response
from app.trading.types import StrategyName


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/predictions", tags=["predictions"])


@router.get("/latest", response_model=list[StrategyPredictionResponse])
def latest_predictions(
    artifact_name: str = Query(..., min_length=1),
    model_name: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    strategy: StrategyName | None = Query(default=None),
    symbol: str | None = Query(default=None),
    session: Session = Depends(get_db_session),
) -> list[StrategyPredictionResponse]:
    return build_latest_predictions_response(
        session,
        settings,
        artifact_name=artifact_name,
        model_name=model_name,
        limit=limit,
        strategy=strategy,
        symbol=symbol,
    )


@router.get("/artifacts/{artifact_name}", response_model=ModelSummaryResponse)
def prediction_artifact_summary(
    artifact_name: str,
    model_name: str | None = Query(default=None),
    session: Session = Depends(get_db_session),
) -> ModelSummaryResponse:
    return build_model_summary_response(
        session,
        settings,
        artifact_name=artifact_name,
        model_name=model_name,
    )
