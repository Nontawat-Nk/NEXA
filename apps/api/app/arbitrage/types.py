from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class ArbitrageReason:
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


@dataclass(frozen=True)
class ArbitrageLeg:
    exchange: str
    symbol: str
    market_type: str
    side: str
    reference_price: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    role: str


@dataclass(frozen=True)
class QuoteSnapshot:
    instrument_id: int
    exchange_code: str
    exchange_name: str
    symbol: str
    base_asset: str
    quote_asset: str
    market_type: str
    contract_type: str | None
    event_time: datetime
    best_bid_price: Decimal | None
    best_bid_quantity: Decimal | None
    best_ask_price: Decimal | None
    best_ask_quantity: Decimal | None
    spread: Decimal | None
    depth_levels: int


@dataclass(frozen=True)
class FundingSnapshot:
    instrument_id: int
    funding_time: datetime
    funding_rate: Decimal
    mark_price: Decimal | None


@dataclass(frozen=True)
class ArbitrageOpportunityCandidate:
    opportunity_key: str
    opportunity_type: str
    symbol: str | None
    path: str
    direction: str
    primary_exchange: str
    secondary_exchange: str | None
    execution_mode: str
    feasible: bool
    as_of_time: datetime
    gross_edge_bps: Decimal
    net_edge_bps: Decimal
    fee_bps: Decimal
    slippage_bps: Decimal
    funding_edge_bps: Decimal
    estimated_profit_quote: Decimal
    reference_notional: Decimal
    reasons: list[ArbitrageReason] = field(default_factory=list)
    legs: list[ArbitrageLeg] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
    rank: int = 0
