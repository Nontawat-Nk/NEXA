from typing import List

from fastapi import APIRouter, Depends, Query

from app.api.routes.deps import get_market_service
from app.schemas.market import SectorHeatmapItem
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/heatmap", response_model=List[SectorHeatmapItem])
def sector_heatmap(
    timeframe: str = Query(default="1d"),
    service: MarketIntelService = Depends(get_market_service),
) -> List[SectorHeatmapItem]:
    return service.get_sector_heatmap(timeframe)

