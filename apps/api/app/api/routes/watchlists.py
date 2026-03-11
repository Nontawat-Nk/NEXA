from fastapi import APIRouter, Depends

from app.api.routes.deps import get_market_service
from app.schemas.alerts import WatchlistResponse
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/{watchlist_id}", response_model=WatchlistResponse)
def get_watchlist(
    watchlist_id: int, service: MarketIntelService = Depends(get_market_service)
) -> WatchlistResponse:
    return service.get_watchlist(watchlist_id)

