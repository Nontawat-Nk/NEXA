from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from app.trading.types import MarketType, StrategyName, StrategySignalPayload, TradingFeatureSnapshot, TradingRegimeState


@dataclass(frozen=True)
class SimulationParameters:
    initial_capital: Decimal
    spot_fee_bps: Decimal
    spot_slippage_bps: Decimal
    futures_fee_bps: Decimal
    futures_slippage_bps: Decimal


@dataclass(frozen=True)
class HistoricalOpenBar:
    instrument_id: int
    symbol: str
    interval: str
    open_time: datetime
    close_time: datetime
    open_price: Decimal


@dataclass(frozen=True)
class HistoricalFrame:
    timestamp: datetime
    interval: str
    snapshots: list[TradingFeatureSnapshot]
    regime: TradingRegimeState | None
    open_bars: dict[str, HistoricalOpenBar] = field(default_factory=dict)


@dataclass(frozen=True)
class HistoricalDataset:
    interval: str
    frames: list[HistoricalFrame]

    @property
    def timestamps(self) -> list[datetime]:
        return [frame.timestamp for frame in self.frames]

    def slice_by_index(self, start_index: int, end_index: int) -> HistoricalDataset:
        return HistoricalDataset(interval=self.interval, frames=self.frames[start_index:end_index])


@dataclass(frozen=True)
class PendingOrder:
    instrument_id: int
    signal: StrategySignalPayload
    execution_time: datetime
    equity_at_signal: Decimal


@dataclass
class SimulatedPosition:
    strategy: StrategyName
    market_type: MarketType
    instrument_id: int
    symbol: str
    interval: str
    quantity: Decimal
    average_entry_price: Decimal | None
    realized_pnl: Decimal
    fees_paid: Decimal
    last_mark_price: Decimal | None
    opened_at: datetime | None
    entry_regime: str | None
    entry_fee_reserve: Decimal


@dataclass(frozen=True)
class ExecutionRecord:
    strategy: str
    symbol: str
    market_type: str
    interval: str
    signal_time: datetime
    execution_time: datetime
    side: str
    quantity: Decimal
    reference_price: Decimal
    fill_price: Decimal
    gross_notional: Decimal
    fee_paid: Decimal
    slippage_bps: Decimal


@dataclass(frozen=True)
class TradeRecord:
    strategy: str
    symbol: str
    market_type: str
    regime: str
    direction: str
    entry_time: datetime
    exit_time: datetime
    quantity: Decimal
    entry_price: Decimal
    exit_price: Decimal
    gross_pnl: Decimal
    fee_paid: Decimal
    net_pnl: Decimal
    hold_seconds: int


@dataclass(frozen=True)
class EquityPoint:
    timestamp: datetime
    phase: str
    equity: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    fees_paid: Decimal
    drawdown: Decimal = Decimal("0")


@dataclass(frozen=True)
class BreakdownMetrics:
    trades: int
    net_pnl: Decimal
    win_rate: float
    profit_factor: float
    expectancy: Decimal


@dataclass(frozen=True)
class PerformanceMetrics:
    total_return: float
    sharpe: float
    sortino: float
    calmar: float
    max_drawdown: float
    profit_factor: float
    expectancy: Decimal
    turnover: float
    hold_time_hours: float
    final_equity: Decimal
    net_pnl: Decimal
    trade_count: int
    per_symbol: dict[str, BreakdownMetrics] = field(default_factory=dict)
    per_regime: dict[str, BreakdownMetrics] = field(default_factory=dict)


@dataclass(frozen=True)
class BacktestRunResult:
    name: str
    strategies: list[str]
    start_time: datetime | None
    end_time: datetime | None
    initial_capital: Decimal
    metrics: PerformanceMetrics
    equity_curve: list[EquityPoint]
    executions: list[ExecutionRecord]
    trades: list[TradeRecord]


@dataclass(frozen=True)
class WalkForwardWindowResult:
    window_id: str
    train_start: datetime | None
    train_end: datetime | None
    test_start: datetime
    test_end: datetime
    portfolio: BacktestRunResult
    strategies: dict[str, BacktestRunResult]


@dataclass(frozen=True)
class BacktestSuiteResult:
    run_name: str
    portfolio: BacktestRunResult
    strategies: dict[str, BacktestRunResult]
    walk_forward: list[WalkForwardWindowResult] = field(default_factory=list)
