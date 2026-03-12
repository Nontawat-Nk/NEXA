from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class BreakdownMetricsResponse(BaseModel):
    trades: int
    net_pnl: Decimal
    win_rate: float
    profit_factor: float
    expectancy: Decimal


class PerformanceMetricsResponse(BaseModel):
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
    per_symbol: dict[str, BreakdownMetricsResponse]
    per_regime: dict[str, BreakdownMetricsResponse]


class EquityPointResponse(BaseModel):
    timestamp: datetime
    phase: str
    equity: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    fees_paid: Decimal
    drawdown: Decimal


class ExecutionRecordResponse(BaseModel):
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


class TradeRecordResponse(BaseModel):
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


class BacktestRunResultResponse(BaseModel):
    name: str
    strategies: list[str]
    start_time: datetime | None = None
    end_time: datetime | None = None
    initial_capital: Decimal
    metrics: PerformanceMetricsResponse
    equity_curve: list[EquityPointResponse]
    executions: list[ExecutionRecordResponse]
    trades: list[TradeRecordResponse]


class BacktestRunListItemResponse(BaseModel):
    run_name: str
    strategies: list[str]
    has_walk_forward: bool
    generated_at: datetime | None = None
    portfolio: BacktestRunResultResponse


class WalkForwardWindowSummaryResponse(BaseModel):
    window_id: str
    train_start: datetime | None = None
    train_end: datetime | None = None
    test_start: datetime
    test_end: datetime
    portfolio_metrics: PerformanceMetricsResponse


class BacktestRunDetailResponse(BaseModel):
    run_name: str
    strategies: list[str]
    has_walk_forward: bool
    portfolio: BacktestRunResultResponse
    walk_forward: list[WalkForwardWindowSummaryResponse]
