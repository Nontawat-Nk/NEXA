from typing import List

from fastapi import APIRouter, Depends, Query

from app.api.routes.deps import get_market_service
from app.schemas.market import ProtocolLeaderItem
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/leaders", response_model=List[ProtocolLeaderItem])
def protocol_leaders(
    metric: str = Query(default="fees"),
    period: str = Query(default="7d"),
    service: MarketIntelService = Depends(get_market_service),
) -> List[ProtocolLeaderItem]:
    return service.get_protocol_leaders(metric, period)

