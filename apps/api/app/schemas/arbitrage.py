from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class ArbitrageReasonResponse(BaseModel):
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


class ArbitrageLegResponse(BaseModel):
    exchange: str
    symbol: str
    market_type: str
    side: str
    reference_price: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    role: str


class ArbitrageOpportunityResponse(BaseModel):
    key: str
    opportunity_type: str
    symbol: str | None = None
    path: str
    direction: str
    primary_exchange: str
    secondary_exchange: str | None = None
    execution_mode: str
    feasible: bool
    rank: int
    as_of_time: datetime
    evaluated_at: datetime
    gross_edge_bps: Decimal
    net_edge_bps: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    funding_edge_bps: Decimal
    estimated_profit_quote: Decimal
    reference_notional: Decimal
    reasons: list[ArbitrageReasonResponse]
    legs: list[ArbitrageLegResponse]
    metadata: dict[str, str]
