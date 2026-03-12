from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.arbitrage import ArbitrageOpportunityResponse
from app.services.arbitrage_service import build_ranked_arbitrage_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/arbitrage", tags=["arbitrage"])


@router.get("/opportunities", response_model=list[ArbitrageOpportunityResponse])
def ranked_arbitrage_opportunities(
    limit: int = Query(default=50, ge=1, le=200),
    feasible_only: bool = Query(default=True),
    refresh: bool = Query(default=True),
    session: Session = Depends(get_db_session),
) -> list[ArbitrageOpportunityResponse]:
    return build_ranked_arbitrage_response(
        session,
        settings,
        limit=limit,
        feasible_only=feasible_only,
        refresh=refresh,
    )
