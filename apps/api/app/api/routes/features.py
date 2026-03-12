from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.features import FeatureSnapshotResponse
from app.services.feature_service import build_latest_feature_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/features", tags=["features"])


@router.get("/{symbol}/latest", response_model=FeatureSnapshotResponse)
def latest_features(
    symbol: str,
    interval: str = Query(default="1m"),
    session: Session = Depends(get_db_session),
) -> FeatureSnapshotResponse:
    return build_latest_feature_response(session, symbol, interval)
