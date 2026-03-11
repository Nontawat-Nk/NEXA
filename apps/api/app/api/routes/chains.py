from typing import List

from fastapi import APIRouter, Depends, Query

from app.api.routes.deps import get_market_service
from app.schemas.market import ChainHeatmapItem
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/heatmap", response_model=List[ChainHeatmapItem])
def chain_heatmap(
    timeframe: str = Query(default="1d"),
    service: MarketIntelService = Depends(get_market_service),
) -> List[ChainHeatmapItem]:
    return service.get_chain_heatmap(timeframe)

