from __future__ import annotations

from decimal import Decimal

from app.backtesting.metrics import calculate_metrics
from app.backtesting.strategies import generate_signal, rank_snapshots
from app.backtesting.types import (
    BacktestRunResult,
    EquityPoint,
    ExecutionRecord,
    HistoricalDataset,
    PendingOrder,
    SimulatedPosition,
    SimulationParameters,
    TradeRecord,
)
from app.trading.helpers import order_side_for_delta, signed_quantity_for_direction, signed_unrealized_pnl
from app.trading.paper_broker import apply_slippage, compute_position_update
from app.trading.types import MarketType, StrategyName


ZERO = Decimal("0")
class BacktestEngine:
    def __init__(self, simulation: SimulationParameters) -> None:
        self.simulation = simulation

    def run(
        self,
        *,
        name: str,
        dataset: HistoricalDataset,
        strategies: list[StrategyName],
    ) -> BacktestRunResult:
        positions: dict[tuple[str, str], SimulatedPosition] = {}
        executions: list[ExecutionRecord] = []
        trades: list[TradeRecord] = []
        equity_curve: list[EquityPoint] = []
        realized_pnl = Decimal("0")
        fees_paid = Decimal("0")

        for frame in dataset.frames:
            for snapshot in frame.snapshots:
                for position in positions.values():
                    if position.symbol == snapshot.symbol:
                        position.last_mark_price = snapshot.close_price

            unrealized_pnl = self._unrealized_pnl(positions)
            equity_curve.append(
                EquityPoint(
                    timestamp=frame.timestamp,
                    phase="close",
                    equity=self.simulation.initial_capital + realized_pnl + unrealized_pnl - fees_paid,
                    realized_pnl=realized_pnl,
                    unrealized_pnl=unrealized_pnl,
                    fees_paid=fees_paid,
                )
            )

            if frame.regime is None:
                continue

            portfolio_equity = equity_curve[-1].equity
            pending_orders = self._build_pending_orders(frame=frame, strategies=strategies, portfolio_equity=portfolio_equity)

            for pending_order in pending_orders:
                open_bar = frame.open_bars.get(pending_order.signal.symbol)
                if open_bar is None:
                    continue
                execution, trade, realized_delta, fee_delta = self._execute_order(
                    pending_order=pending_order,
                    execution_price=open_bar.open_price,
                    positions=positions,
                    execution_time=open_bar.open_time,
                )
                if execution is not None:
                    executions.append(execution)
                if trade is not None:
                    trades.append(trade)
                realized_pnl += realized_delta
                fees_paid += fee_delta

        if dataset.frames:
            last_frame = dataset.frames[-1]
            close_trades, close_executions, realized_delta, fee_delta = self._force_close_positions(
                positions=positions,
                timestamp=last_frame.timestamp,
                close_prices={snapshot.symbol: snapshot.close_price for snapshot in last_frame.snapshots},
            )
            trades.extend(close_trades)
            executions.extend(close_executions)
            realized_pnl += realized_delta
            fees_paid += fee_delta
            equity_curve.append(
                EquityPoint(
                    timestamp=last_frame.timestamp,
                    phase="finalize",
                    equity=self.simulation.initial_capital + realized_pnl - fees_paid,
                    realized_pnl=realized_pnl,
                    unrealized_pnl=Decimal("0"),
                    fees_paid=fees_paid,
                )
            )

        metrics = calculate_metrics(
            initial_capital=self.simulation.initial_capital,
            equity_curve=equity_curve,
            executions=executions,
            trades=trades,
        )
        start_time = dataset.frames[0].timestamp if dataset.frames else None
        end_time = dataset.frames[-1].timestamp if dataset.frames else None
        return BacktestRunResult(
            name=name,
            strategies=[strategy.value for strategy in strategies],
            start_time=start_time,
            end_time=end_time,
            initial_capital=self.simulation.initial_capital,
            metrics=metrics,
            equity_curve=equity_curve,
            executions=executions,
            trades=trades,
        )

    def _build_pending_orders(
        self,
        *,
        frame,
        strategies: list[StrategyName],
        portfolio_equity: Decimal,
    ) -> list[PendingOrder]:
        pending_orders: list[PendingOrder] = []
        cross_section_ranks = rank_snapshots(frame.snapshots)
        for snapshot in frame.snapshots:
            for strategy in strategies:
                signal = generate_signal(
                    strategy,
                    snapshot,
                    frame.regime,
                    cross_section_rank=cross_section_ranks.get(snapshot.symbol, 0.0),
                )
                if signal is None:
                    continue
                pending_orders.append(
                    PendingOrder(
                        instrument_id=snapshot.instrument_id,
                        signal=signal,
                        execution_time=frame.timestamp,
                        equity_at_signal=portfolio_equity,
                    )
                )
        return pending_orders

    def _execute_order(
        self,
        *,
        pending_order: PendingOrder,
        execution_price: Decimal,
        positions: dict[tuple[str, str], SimulatedPosition],
        execution_time,
    ) -> tuple[ExecutionRecord | None, TradeRecord | None, Decimal, Decimal]:
        key = (pending_order.signal.strategy.value, pending_order.signal.symbol)
        position = positions.get(key)
        current_quantity = position.quantity if position is not None else ZERO
        current_average_entry = position.average_entry_price if position is not None else None
        target_notional = pending_order.equity_at_signal * pending_order.signal.sizing_hint.notional_fraction
        target_quantity = self._quantize_quantity(target_notional / execution_price) if execution_price > 0 else ZERO
        target_signed_quantity = signed_quantity_for_direction(pending_order.signal.direction, target_quantity)
        quantity_delta = self._quantize_quantity(target_signed_quantity - current_quantity)
        if quantity_delta == 0:
            return None, None, ZERO, ZERO

        market_type = pending_order.signal.market_type
        side = order_side_for_delta(quantity_delta).value
        slippage_bps = self._slippage_bps(market_type)
        fee_bps = self._fee_bps(market_type)
        fill_price = apply_slippage(execution_price, side=side, slippage_bps=slippage_bps)
        gross_notional = self._quantize_price(abs(quantity_delta) * fill_price)
        fee_paid = self._quantize_price(gross_notional * fee_bps / Decimal("10000"))
        position_update = compute_position_update(
            current_quantity=current_quantity,
            current_average_entry=current_average_entry,
            fill_quantity_delta=quantity_delta,
            fill_price=fill_price,
        )

        closing_quantity = self._closing_quantity(current_quantity=current_quantity, quantity_delta=quantity_delta)
        closing_fee = ZERO
        opening_fee = fee_paid
        trade_record = None

        if closing_quantity > 0:
            closing_fee = self._quantize_price(fee_paid * (closing_quantity / abs(quantity_delta)))
            opening_fee = fee_paid - closing_fee
            entry_fee_component = ZERO
            if position is not None and current_quantity != 0:
                entry_fee_component = self._quantize_price(position.entry_fee_reserve * (closing_quantity / abs(current_quantity)))
                position.entry_fee_reserve -= entry_fee_component
            trade_record = TradeRecord(
                strategy=pending_order.signal.strategy.value,
                symbol=pending_order.signal.symbol,
                market_type=pending_order.signal.market_type.value,
                regime=position.entry_regime if position is not None and position.entry_regime is not None else pending_order.signal.regime,
                direction="long" if current_quantity > 0 else "short",
                entry_time=position.opened_at if position is not None and position.opened_at is not None else execution_time,
                exit_time=execution_time,
                quantity=closing_quantity,
                entry_price=current_average_entry or fill_price,
                exit_price=fill_price,
                gross_pnl=position_update.realized_pnl_delta,
                fee_paid=entry_fee_component + closing_fee,
                net_pnl=position_update.realized_pnl_delta - entry_fee_component - closing_fee,
                hold_seconds=max(int((execution_time - position.opened_at).total_seconds()), 0) if position is not None and position.opened_at is not None else 0,
            )

        execution_record = ExecutionRecord(
            strategy=pending_order.signal.strategy.value,
            symbol=pending_order.signal.symbol,
            market_type=pending_order.signal.market_type.value,
            interval=pending_order.signal.interval,
            signal_time=pending_order.signal.as_of_time,
            execution_time=execution_time,
            side=side,
            quantity=abs(quantity_delta),
            reference_price=execution_price,
            fill_price=fill_price,
            gross_notional=gross_notional,
            fee_paid=fee_paid,
            slippage_bps=slippage_bps,
        )

        if position_update.quantity == 0:
            positions.pop(key, None)
        else:
            opened_at = position.opened_at if position is not None else None
            entry_regime = position.entry_regime if position is not None else None
            entry_fee_reserve = position.entry_fee_reserve if position is not None else ZERO
            if position_update.action in {"open", "reverse"}:
                opened_at = execution_time
                entry_regime = pending_order.signal.regime
                entry_fee_reserve = opening_fee
            elif position_update.action == "add":
                entry_fee_reserve += fee_paid
            elif position_update.action == "reduce":
                entry_fee_reserve = max(entry_fee_reserve, ZERO)

            positions[key] = SimulatedPosition(
                strategy=pending_order.signal.strategy,
                market_type=pending_order.signal.market_type,
                instrument_id=pending_order.instrument_id,
                symbol=pending_order.signal.symbol,
                interval=pending_order.signal.interval,
                quantity=position_update.quantity,
                average_entry_price=position_update.average_entry_price,
                realized_pnl=position_update.realized_pnl_delta,
                fees_paid=fee_paid,
                last_mark_price=fill_price,
                opened_at=opened_at,
                entry_regime=entry_regime,
                entry_fee_reserve=entry_fee_reserve,
            )

        return execution_record, trade_record, position_update.realized_pnl_delta, fee_paid

    def _force_close_positions(
        self,
        *,
        positions: dict[tuple[str, str], SimulatedPosition],
        timestamp,
        close_prices: dict[str, Decimal],
    ) -> tuple[list[TradeRecord], list[ExecutionRecord], Decimal, Decimal]:
        trades: list[TradeRecord] = []
        executions: list[ExecutionRecord] = []
        realized_pnl = ZERO
        fees_paid = ZERO

        for key in list(positions.keys()):
            position = positions.pop(key)
            close_price = close_prices.get(position.symbol, position.last_mark_price or position.average_entry_price or ZERO)
            if close_price <= 0:
                continue
            side = "sell" if position.quantity > 0 else "buy"
            slippage_bps = self._slippage_bps(position.market_type)
            fee_bps = self._fee_bps(position.market_type)
            fill_price = apply_slippage(close_price, side=side, slippage_bps=slippage_bps)
            gross_notional = self._quantize_price(abs(position.quantity) * fill_price)
            fee_paid = self._quantize_price(gross_notional * fee_bps / Decimal("10000"))
            gross_pnl = signed_unrealized_pnl(position.quantity, position.average_entry_price, fill_price)
            trade_fee = position.entry_fee_reserve + fee_paid
            trades.append(
                TradeRecord(
                    strategy=position.strategy.value,
                    symbol=position.symbol,
                    market_type=position.market_type.value,
                    regime=position.entry_regime or "unknown",
                    direction="long" if position.quantity > 0 else "short",
                    entry_time=position.opened_at or timestamp,
                    exit_time=timestamp,
                    quantity=abs(position.quantity),
                    entry_price=position.average_entry_price or fill_price,
                    exit_price=fill_price,
                    gross_pnl=gross_pnl,
                    fee_paid=trade_fee,
                    net_pnl=gross_pnl - trade_fee,
                    hold_seconds=max(int((timestamp - position.opened_at).total_seconds()), 0) if position.opened_at is not None else 0,
                )
            )
            executions.append(
                ExecutionRecord(
                    strategy=position.strategy.value,
                    symbol=position.symbol,
                    market_type=position.market_type.value,
                    interval=position.interval,
                    signal_time=timestamp,
                    execution_time=timestamp,
                    side=side,
                    quantity=abs(position.quantity),
                    reference_price=close_price,
                    fill_price=fill_price,
                    gross_notional=gross_notional,
                    fee_paid=fee_paid,
                    slippage_bps=slippage_bps,
                )
            )
            realized_pnl += gross_pnl
            fees_paid += fee_paid

        return trades, executions, realized_pnl, fees_paid

    def _unrealized_pnl(self, positions: dict[tuple[str, str], SimulatedPosition]) -> Decimal:
        unrealized = ZERO
        for position in positions.values():
            mark_price = position.last_mark_price or position.average_entry_price or ZERO
            unrealized += signed_unrealized_pnl(position.quantity, position.average_entry_price, mark_price)
        return unrealized

    def _slippage_bps(self, market_type: MarketType) -> Decimal:
        return self.simulation.spot_slippage_bps if market_type is MarketType.SPOT else self.simulation.futures_slippage_bps

    def _fee_bps(self, market_type: MarketType) -> Decimal:
        return self.simulation.spot_fee_bps if market_type is MarketType.SPOT else self.simulation.futures_fee_bps

    def _quantize_quantity(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.00000001"))

    def _quantize_price(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.00000001"))

    def _closing_quantity(self, *, current_quantity: Decimal, quantity_delta: Decimal) -> Decimal:
        if current_quantity == 0:
            return ZERO
        if current_quantity > 0 and quantity_delta > 0:
            return ZERO
        if current_quantity < 0 and quantity_delta < 0:
            return ZERO
        return min(abs(current_quantity), abs(quantity_delta))
