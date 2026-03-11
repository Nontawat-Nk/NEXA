from fastapi import APIRouter, Depends

from app.api.routes.deps import get_market_service
from app.schemas.market import CapitalFlowResponse, MarketOverviewResponse, MarketRegimeResponse, RadarResponse
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/regime", response_model=MarketRegimeResponse)
def get_regime(service: MarketIntelService = Depends(get_market_service)) -> MarketRegimeResponse:
    return service.get_market_regime()


@router.get("/overview", response_model=MarketOverviewResponse)
def get_overview(service: MarketIntelService = Depends(get_market_service)) -> MarketOverviewResponse:
    return service.get_market_overview()


@router.get("/capital-flow", response_model=CapitalFlowResponse)
def get_capital_flow(service: MarketIntelService = Depends(get_market_service)) -> CapitalFlowResponse:
    return service.get_capital_flow_map()


@router.get("/radar", response_model=RadarResponse)
def get_radar(service: MarketIntelService = Depends(get_market_service)) -> RadarResponse:
    return service.get_radar()

