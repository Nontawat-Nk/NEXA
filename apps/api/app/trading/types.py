from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum


class StrategyName(str, Enum):
    SPOT_TREND_ROTATION = "spot_trend_rotation"
    FUTURES_MOMENTUM_ORDERFLOW = "futures_momentum_orderflow"


class MarketType(str, Enum):
    SPOT = "spot"
    FUTURES = "futures"


class SignalDirection(str, Enum):
    LONG = "long"
    SHORT = "short"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class SignalReason:
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


@dataclass(frozen=True)
class SignalTarget:
    label: str
    price: Decimal


@dataclass(frozen=True)
class SizingHint:
    notional_fraction: Decimal
    max_position_fraction: Decimal
    risk_fraction: Decimal


@dataclass(frozen=True)
class TradingFeatureSnapshot:
    instrument_id: int
    symbol: str
    interval: str
    as_of_time: datetime
    feature_version: str
    close_price: Decimal
    trend_sma_20_gap_bps: float | None = None
    trend_sma_50_gap_bps: float | None = None
    trend_ema_21_slope_bps: float | None = None
    momentum_return_1_bps: float | None = None
    momentum_return_5_bps: float | None = None
    momentum_return_20_bps: float | None = None
    momentum_rsi_14: float | None = None
    volatility_realized_20: float | None = None
    volatility_atr_14_bps: float | None = None
    volatility_range_20_bps: float | None = None
    micro_spread_bps: float | None = None
    micro_orderbook_imbalance_top5: float | None = None
    micro_trade_imbalance_50: float | None = None
    derivatives_funding_rate: float | None = None
    derivatives_open_interest_change_1_pct: float | None = None
    derivatives_open_interest_value: float | None = None
    flow_taker_buy_ratio_20: float | None = None


@dataclass(frozen=True)
class TradingRegimeState:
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


@dataclass(frozen=True)
class StrategySignalPayload:
    strategy: StrategyName
    market_type: MarketType
    symbol: str
    interval: str
    as_of_time: datetime
    direction: SignalDirection
    confidence: Decimal
    regime: str
    reasons: list[SignalReason]
    entry: Decimal
    stop: Decimal
    targets: list[SignalTarget]
    rr: Decimal
    sizing_hint: SizingHint
    signal_version: str


@dataclass(frozen=True)
class PersistedStrategySignal:
    id: int
    instrument_id: int
    payload: StrategySignalPayload


@dataclass(frozen=True)
class PaperExecution:
    signal_id: int
    instrument_id: int
    strategy: StrategyName
    market_type: MarketType
    interval: str
    side: OrderSide
    quantity: Decimal
    reference_price: Decimal
    fill_price: Decimal
    gross_notional: Decimal
    fee_paid: Decimal
    slippage_bps: Decimal
    filled_at: datetime


@dataclass(frozen=True)
class PositionState:
    strategy: StrategyName
    market_type: MarketType
    instrument_id: int
    symbol: str
    interval: str
    quantity: Decimal
    average_entry_price: Decimal | None
    realized_pnl: Decimal
    fees_paid: Decimal
    last_fill_price: Decimal | None
    last_fill_at: datetime | None


@dataclass(frozen=True)
class PositionUpdate:
    quantity: Decimal
    average_entry_price: Decimal | None
    realized_pnl_delta: Decimal
    action: str


@dataclass(frozen=True)
class PortfolioSummary:
    initial_capital: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    fees_paid: Decimal
    equity: Decimal
    open_positions: int


@dataclass(frozen=True)
class StrategyBatchResult:
    signals: list[PersistedStrategySignal] = field(default_factory=list)
    executed_signals: list[int] = field(default_factory=list)
