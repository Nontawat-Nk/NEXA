from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from decimal import Decimal

from app.backtesting.types import BreakdownMetrics, EquityPoint, ExecutionRecord, PerformanceMetrics, TradeRecord


SECONDS_PER_YEAR = 365.25 * 24 * 60 * 60


def attach_drawdown(points: list[EquityPoint]) -> list[EquityPoint]:
    peak = None
    enriched: list[EquityPoint] = []
    for point in points:
        peak = point.equity if peak is None else max(peak, point.equity)
        drawdown = Decimal("0")
        if peak and peak > 0:
            drawdown = (point.equity / peak) - Decimal("1")
        enriched.append(
            EquityPoint(
                timestamp=point.timestamp,
                phase=point.phase,
                equity=point.equity,
                realized_pnl=point.realized_pnl,
                unrealized_pnl=point.unrealized_pnl,
                fees_paid=point.fees_paid,
                drawdown=drawdown,
            )
        )
    return enriched


def calculate_metrics(
    *,
    initial_capital: Decimal,
    equity_curve: list[EquityPoint],
    executions: list[ExecutionRecord],
    trades: list[TradeRecord],
) -> PerformanceMetrics:
    curve = attach_drawdown(equity_curve)
    final_equity = curve[-1].equity if curve else initial_capital
    net_pnl = final_equity - initial_capital
    total_return = float((final_equity / initial_capital) - Decimal("1")) if initial_capital > 0 else 0.0
    returns = _period_returns(curve)
    periods_per_year = _periods_per_year(curve)
    sharpe = _sharpe_ratio(returns, periods_per_year)
    sortino = _sortino_ratio(returns, periods_per_year)
    max_drawdown = min((float(point.drawdown) for point in curve), default=0.0)
    calmar = _calmar_ratio(total_return, max_drawdown, curve)
    profit_factor = _profit_factor(trades)
    expectancy = _expectancy(trades)
    turnover = float(sum((record.gross_notional for record in executions), Decimal("0")) / initial_capital) if initial_capital > 0 else 0.0
    hold_time_hours = _average_hold_time_hours(trades)
    return PerformanceMetrics(
        total_return=total_return,
        sharpe=sharpe,
        sortino=sortino,
        calmar=calmar,
        max_drawdown=abs(max_drawdown),
        profit_factor=profit_factor,
        expectancy=expectancy,
        turnover=turnover,
        hold_time_hours=hold_time_hours,
        final_equity=final_equity,
        net_pnl=net_pnl,
        trade_count=len(trades),
        per_symbol=_build_breakdown(trades, key=lambda trade: trade.symbol),
        per_regime=_build_breakdown(trades, key=lambda trade: trade.regime),
    )


def _period_returns(curve: list[EquityPoint]) -> list[float]:
    returns: list[float] = []
    for previous, current in zip(curve, curve[1:]):
        if previous.equity <= 0:
            continue
        returns.append(float((current.equity / previous.equity) - Decimal("1")))
    return returns


def _periods_per_year(curve: list[EquityPoint]) -> float:
    if len(curve) < 2:
        return 0.0
    deltas = [
        (current.timestamp - previous.timestamp).total_seconds()
        for previous, current in zip(curve, curve[1:])
        if current.timestamp > previous.timestamp
    ]
    if not deltas:
        return 0.0
    average_delta = sum(deltas) / len(deltas)
    if average_delta <= 0:
        return 0.0
    return SECONDS_PER_YEAR / average_delta


def _sharpe_ratio(returns: list[float], periods_per_year: float) -> float:
    if len(returns) < 2 or periods_per_year <= 0:
        return 0.0
    mean_return = sum(returns) / len(returns)
    variance = sum((value - mean_return) ** 2 for value in returns) / (len(returns) - 1)
    if variance <= 0:
        return 0.0
    return (mean_return / math.sqrt(variance)) * math.sqrt(periods_per_year)


def _sortino_ratio(returns: list[float], periods_per_year: float) -> float:
    if len(returns) < 2 or periods_per_year <= 0:
        return 0.0
    mean_return = sum(returns) / len(returns)
    downside = [value for value in returns if value < 0]
    if not downside:
        return 0.0
    downside_variance = sum(value * value for value in downside) / len(downside)
    if downside_variance <= 0:
        return 0.0
    return (mean_return / math.sqrt(downside_variance)) * math.sqrt(periods_per_year)


def _calmar_ratio(total_return: float, max_drawdown: float, curve: list[EquityPoint]) -> float:
    if not curve or max_drawdown == 0:
        return 0.0
    duration_seconds = (curve[-1].timestamp - curve[0].timestamp).total_seconds()
    if duration_seconds <= 0:
        return 0.0
    annualized_return = (1.0 + total_return) ** (SECONDS_PER_YEAR / duration_seconds) - 1.0
    return annualized_return / abs(max_drawdown)


def _profit_factor(trades: list[TradeRecord]) -> float:
    gross_profit = sum((trade.net_pnl for trade in trades if trade.net_pnl > 0), Decimal("0"))
    gross_loss = abs(sum((trade.net_pnl for trade in trades if trade.net_pnl < 0), Decimal("0")))
    if gross_loss == 0:
        return float(gross_profit) if gross_profit > 0 else 0.0
    return float(gross_profit / gross_loss)


def _expectancy(trades: list[TradeRecord]) -> Decimal:
    if not trades:
        return Decimal("0")
    return sum((trade.net_pnl for trade in trades), Decimal("0")) / Decimal(len(trades))


def _average_hold_time_hours(trades: list[TradeRecord]) -> float:
    if not trades:
        return 0.0
    return sum(trade.hold_seconds for trade in trades) / len(trades) / 3600.0


def _build_breakdown(
    trades: list[TradeRecord],
    *,
    key,
) -> dict[str, BreakdownMetrics]:
    grouped: dict[str, list[TradeRecord]] = defaultdict(list)
    for trade in trades:
        grouped[key(trade)].append(trade)
    return {
        label: BreakdownMetrics(
            trades=len(group),
            net_pnl=sum((trade.net_pnl for trade in group), Decimal("0")),
            win_rate=(sum(1 for trade in group if trade.net_pnl > 0) / len(group)) if group else 0.0,
            profit_factor=_profit_factor(group),
            expectancy=_expectancy(group),
        )
        for label, group in grouped.items()
    }
