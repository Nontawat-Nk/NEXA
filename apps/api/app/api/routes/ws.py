from fastapi import APIRouter, Depends, WebSocket

from app.api.routes.deps import get_market_service
from app.services.market_service import MarketIntelService
from app.services.streaming.broadcaster import stream_json


router = APIRouter()


@router.websocket("/ws/market")
async def market_socket(
    websocket: WebSocket, service: MarketIntelService = Depends(get_market_service)
) -> None:
    await stream_json(websocket, service.build_market_stream_event, interval_seconds=1.5)


@router.websocket("/ws/assets/{symbol}")
async def asset_socket(
    websocket: WebSocket, symbol: str, service: MarketIntelService = Depends(get_market_service)
) -> None:
    await stream_json(websocket, lambda: service.build_asset_stream_event(symbol), interval_seconds=1.5)


@router.websocket("/ws/alerts")
async def alerts_socket(
    websocket: WebSocket, service: MarketIntelService = Depends(get_market_service)
) -> None:
    await stream_json(websocket, service.build_alert_stream_event, interval_seconds=3.0)


@router.websocket("/ws/watchlist/{watchlist_id}")
async def watchlist_socket(
    websocket: WebSocket, watchlist_id: int, service: MarketIntelService = Depends(get_market_service)
) -> None:
    await stream_json(websocket, lambda: service.build_watchlist_stream_event(watchlist_id), interval_seconds=3.0)

