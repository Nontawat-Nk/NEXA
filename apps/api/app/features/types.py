from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class CandleInput:
    open_time: datetime
    close_time: datetime
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float
    quote_volume: float
    taker_buy_quote_volume: float
    is_closed: bool


@dataclass(frozen=True)
class TradeInput:
    trade_time: datetime
    price: float
    quantity: float
    quote_quantity: float
    is_buyer_maker: bool


@dataclass(frozen=True)
class OrderBookLevelInput:
    side: str
    level_index: int
    price: float
    quantity: float


@dataclass(frozen=True)
class OrderBookSnapshotInput:
    event_time: datetime
    best_bid_price: float | None
    best_bid_quantity: float | None
    best_ask_price: float | None
    best_ask_quantity: float | None
    levels: list[OrderBookLevelInput]


@dataclass(frozen=True)
class FundingRateInput:
    funding_time: datetime
    funding_rate: float
    mark_price: float | None


@dataclass(frozen=True)
class OpenInterestInput:
    snapshot_time: datetime
    open_interest: float
    open_interest_value: float | None


@dataclass(frozen=True)
class FeatureInputBundle:
    instrument_id: int
    symbol: str
    interval: str
    candles: list[CandleInput]
    trades: list[TradeInput]
    order_book: OrderBookSnapshotInput | None
    funding_rate: FundingRateInput | None
    open_interest: list[OpenInterestInput]


@dataclass(frozen=True)
class ComputedFeatureSnapshot:
    instrument_id: int
    symbol: str
    interval: str
    feature_version: str
    as_of_time: datetime
    source_bar_open_time: datetime
    source_bar_close_time: datetime
    close_price: float
    features: dict[str, float | None]
    input_bar_count: int
    input_trade_count: int
    input_orderbook_levels: int


@dataclass(frozen=True)
class RegimeReason:
    key: str
    value: float
    threshold: float
    comparison: str
    message: str


@dataclass(frozen=True)
class ComputedRegimeState:
    interval: str
    feature_version: str
    as_of_time: datetime
    regime: str
    confidence: float
    trend_score: float
    momentum_score: float
    volatility_score: float
    breadth_score: float
    leverage_score: float
    liquidity_score: float
    instrument_count: int
    leader_symbol: str
    reason_bundle: list[RegimeReason] = field(default_factory=list)
