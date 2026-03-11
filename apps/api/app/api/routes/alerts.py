from typing import List

from fastapi import APIRouter, Depends

from app.api.routes.deps import get_market_service
from app.schemas.alerts import AlertEventResponse, AlertRuleCreate, AlertRuleResponse
from app.services.market_service import MarketIntelService


router = APIRouter()


@router.get("/feed", response_model=List[AlertEventResponse])
def alert_feed(service: MarketIntelService = Depends(get_market_service)) -> List[AlertEventResponse]:
    return service.get_alert_feed()


@router.post("/rules", response_model=AlertRuleResponse)
def create_alert_rule(
    payload: AlertRuleCreate, service: MarketIntelService = Depends(get_market_service)
) -> AlertRuleResponse:
    return service.create_alert_rule(payload)

