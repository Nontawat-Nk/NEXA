from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class SignalReasonResponse(BaseModel):
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


class SignalTargetResponse(BaseModel):
    label: str
    price: Decimal


class SizingHintResponse(BaseModel):
    notional_fraction: Decimal
    max_position_fraction: Decimal
    risk_fraction: Decimal


class StrategySignalResponse(BaseModel):
    strategy: str
    symbol: str
    direction: str
    confidence: Decimal
    regime: str
    reasons: list[SignalReasonResponse]
    entry: Decimal
    stop: Decimal
    targets: list[SignalTargetResponse]
    rr: Decimal
    sizing_hint: SizingHintResponse
    market_type: str
    interval: str
    as_of_time: datetime
    signal_version: str


class PaperPositionResponse(BaseModel):
    strategy: str
    market_type: str
    symbol: str
    interval: str
    quantity: Decimal
    average_entry_price: Decimal | None = None
    mark_price: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    fees_paid: Decimal
    net_pnl: Decimal
    last_fill_price: Decimal | None = None
    last_fill_at: datetime | None = None


class PortfolioPnlResponse(BaseModel):
    initial_capital: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    fees_paid: Decimal
    net_pnl: Decimal
    equity: Decimal
    open_positions: int


class TradeJournalEntryResponse(BaseModel):
    signal_id: int
    order_id: int
    fill_id: int
    strategy: str
    symbol: str
    action: str
    direction: str
    quantity: Decimal
    fill_price: Decimal
    fee_paid: Decimal
    realized_pnl_delta: Decimal
    position_quantity_after: Decimal
    event_time: datetime
    metadata: dict[str, str]
