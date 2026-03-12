from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class RiskReasonResponse(BaseModel):
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


class RiskEventResponse(BaseModel):
    signal_id: int
    strategy: str
    symbol: str
    market_type: str
    interval: str
    decision: str
    requested_notional_fraction: Decimal
    approved_notional_fraction: Decimal
    requested_quantity: Decimal
    approved_quantity: Decimal
    gross_exposure_after: Decimal
    symbol_exposure_after: Decimal
    strategy_exposure_after: Decimal
    correlation_bucket: str
    correlation_exposure_after: Decimal
    reasons: list[RiskReasonResponse]
    metadata: dict[str, str]
    event_time: datetime
