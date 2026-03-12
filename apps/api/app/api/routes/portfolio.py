from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.trading import PaperPositionResponse, PortfolioPnlResponse, TradeJournalEntryResponse
from app.services.trading_service import build_portfolio_pnl_response, build_positions_response, build_trade_journal_response


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/portfolio", tags=["portfolio"])


@router.get("/positions", response_model=list[PaperPositionResponse])
def positions(
    strategy: str | None = Query(default=None),
    symbol: str | None = Query(default=None),
    session: Session = Depends(get_db_session),
) -> list[PaperPositionResponse]:
    return build_positions_response(session, strategy=strategy, symbol=symbol)


@router.get("/pnl", response_model=PortfolioPnlResponse)
def pnl(session: Session = Depends(get_db_session)) -> PortfolioPnlResponse:
    return build_portfolio_pnl_response(session, settings)


@router.get("/journal", response_model=list[TradeJournalEntryResponse])
def journal(
    limit: int = Query(default=100, ge=1, le=500),
    session: Session = Depends(get_db_session),
) -> list[TradeJournalEntryResponse]:
    return build_trade_journal_response(session, limit=limit)
