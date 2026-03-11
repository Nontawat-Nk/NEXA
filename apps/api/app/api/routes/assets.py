from typing import List

from fastapi import APIRouter, Depends, Query

from app.api.routes.deps import get_market_service
from app.schemas.asset import (
    AssetDerivativesResponse,
    AssetDetailResponse,
    AssetFlowsResponse,
    AssetOverviewResponse,
    AssetSignalResponse,
    OhlcvPointResponse,
)
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("", response_model=List[AssetOverviewResponse])
def list_assets(service: MarketIntelService = Depends(get_market_service)) -> List[AssetOverviewResponse]:
    return service.list_assets()


@router.get("/{symbol}/overview", response_model=AssetOverviewResponse)
def asset_overview(symbol: str, service: MarketIntelService = Depends(get_market_service)) -> AssetOverviewResponse:
    return service.get_asset_overview(symbol)


@router.get("/{symbol}/ohlcv", response_model=List[OhlcvPointResponse])
def asset_ohlcv(
    symbol: str,
    timeframe: str = Query(default="1h"),
    venue: str = Query(default="binance_perp"),
    service: MarketIntelService = Depends(get_market_service),
) -> List[OhlcvPointResponse]:
    return service.get_asset_ohlcv(symbol, timeframe, venue)


@router.get("/{symbol}/derivatives", response_model=AssetDerivativesResponse)
def asset_derivatives(symbol: str, service: MarketIntelService = Depends(get_market_service)) -> AssetDerivativesResponse:
    return service.get_asset_derivatives(symbol)


@router.get("/{symbol}/flows", response_model=AssetFlowsResponse)
def asset_flows(symbol: str, service: MarketIntelService = Depends(get_market_service)) -> AssetFlowsResponse:
    return service.get_asset_flows(symbol)


@router.get("/{symbol}/signals", response_model=AssetSignalResponse)
def asset_signals(
    symbol: str,
    timeframe: str = Query(default="1h"),
    service: MarketIntelService = Depends(get_market_service),
) -> AssetSignalResponse:
    return service.get_asset_signals(symbol, timeframe)


@router.get("/{symbol}", response_model=AssetDetailResponse)
def asset_detail(
    symbol: str,
    timeframe: str = Query(default="1h"),
    venue: str = Query(default="binance_perp"),
    service: MarketIntelService = Depends(get_market_service),
) -> AssetDetailResponse:
    return service.get_asset_detail(symbol, timeframe, venue)

