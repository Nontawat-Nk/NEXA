from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db_session
from app.schemas.trading import StrategySignalResponse
from app.services.trading_service import build_latest_signals_response
from app.trading.types import StrategyName


settings = get_settings()
router = APIRouter(prefix=f"{settings.api_v1_prefix}/signals", tags=["signals"])


@router.get("/latest", response_model=list[StrategySignalResponse])
def latest_signals(
    limit: int = Query(default=50, ge=1, le=200),
    strategy: StrategyName | None = Query(default=None),
    symbol: str | None = Query(default=None),
    session: Session = Depends(get_db_session),
) -> list[StrategySignalResponse]:
    return build_latest_signals_response(session, limit=limit, strategy=strategy, symbol=symbol)
