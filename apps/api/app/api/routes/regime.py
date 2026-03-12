from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.features import RegimeStateResponse
from app.services.feature_service import build_latest_regime_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/regime", tags=["regime"])


@router.get("/latest", response_model=RegimeStateResponse)
def latest_regime_state(
    interval: str = Query(default="1m"),
    session: Session = Depends(get_db_session),
) -> RegimeStateResponse:
    return build_latest_regime_response(session, interval)
