from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.risk.types import RiskDecisionStatus
from app.schemas.risk import RiskEventResponse
from app.services.risk_service import build_risk_events_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/risk", tags=["risk"])


@router.get("/events", response_model=list[RiskEventResponse])
def risk_events(
    limit: int = Query(default=100, ge=1, le=500),
    decision: RiskDecisionStatus | None = Query(default=None),
    session: Session = Depends(get_db_session),
) -> list[RiskEventResponse]:
    return build_risk_events_response(session, limit=limit, decision=decision)
