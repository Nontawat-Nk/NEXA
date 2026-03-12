from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.core.config import Settings
from app.db.repositories.paper_trading import PaperTradingRepository
from app.trading.helpers import order_side_for_delta, signed_quantity_for_direction, signed_unrealized_pnl
from app.trading.types import (
    MarketType,
    PersistedStrategySignal,
    PortfolioSummary,
    PositionState,
    PositionUpdate,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def apply_slippage(reference_price: Decimal, *, side: str, slippage_bps: Decimal) -> Decimal:
    slippage_ratio = slippage_bps / Decimal("10000")
    if side == "buy":
        return (reference_price * (Decimal("1") + slippage_ratio)).quantize(Decimal("0.00000001"))
    return (reference_price * (Decimal("1") - slippage_ratio)).quantize(Decimal("0.00000001"))


def compute_position_update(
    *,
    current_quantity: Decimal,
    current_average_entry: Decimal | None,
    fill_quantity_delta: Decimal,
    fill_price: Decimal,
) -> PositionUpdate:
    if fill_quantity_delta == 0:
        return PositionUpdate(
            quantity=current_quantity,
            average_entry_price=current_average_entry,
            realized_pnl_delta=Decimal("0"),
            action="hold",
        )

    if current_quantity == 0 or (current_quantity > 0 and fill_quantity_delta > 0) or (current_quantity < 0 and fill_quantity_delta < 0):
        new_quantity = current_quantity + fill_quantity_delta
        previous_notional = abs(current_quantity) * (current_average_entry or Decimal("0"))
        added_notional = abs(fill_quantity_delta) * fill_price
        new_average = None
        if new_quantity != 0:
            new_average = ((previous_notional + added_notional) / abs(new_quantity)).quantize(Decimal("0.00000001"))
        return PositionUpdate(
            quantity=new_quantity,
            average_entry_price=new_average,
            realized_pnl_delta=Decimal("0"),
            action="open" if current_quantity == 0 else "add",
        )

    closing_quantity = min(abs(current_quantity), abs(fill_quantity_delta))
    average_entry = current_average_entry or Decimal("0")
    if current_quantity > 0:
        realized = (fill_price - average_entry) * closing_quantity
    else:
        realized = (average_entry - fill_price) * closing_quantity

    remaining_quantity = current_quantity + fill_quantity_delta
    if remaining_quantity == 0:
        return PositionUpdate(
            quantity=Decimal("0"),
            average_entry_price=None,
            realized_pnl_delta=realized,
            action="close",
        )
    if (current_quantity > 0 and remaining_quantity > 0) or (current_quantity < 0 and remaining_quantity < 0):
        return PositionUpdate(
            quantity=remaining_quantity,
            average_entry_price=average_entry,
            realized_pnl_delta=realized,
            action="reduce",
        )
    return PositionUpdate(
        quantity=remaining_quantity,
        average_entry_price=fill_price,
        realized_pnl_delta=realized,
        action="reverse",
    )


@dataclass(frozen=True)
class PaperBrokerExecutionResult:
    order_id: int
    fill_id: int
    executed: bool


class PaperBroker:
    def __init__(self, repository: PaperTradingRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings

    def execute_signal(
        self,
        signal: PersistedStrategySignal,
        *,
        approved_notional_fraction: Decimal | None = None,
    ) -> PaperBrokerExecutionResult | None:
        if self.repository.signal_has_order(signal.id):
            return None

        equity = self.portfolio_summary().equity
        target_fraction = (
            approved_notional_fraction
            if approved_notional_fraction is not None
            else signal.payload.sizing_hint.notional_fraction
        )
        target_notional = equity * target_fraction
        target_quantity = (target_notional / signal.payload.entry).quantize(Decimal("0.00000001"))
        target_signed_quantity = signed_quantity_for_direction(signal.payload.direction, target_quantity)

        current_row = self.repository.get_position(
            strategy=signal.payload.strategy.value,
            instrument_id=signal.instrument_id,
            interval=signal.payload.interval,
        )
        current_quantity = current_row.quantity if current_row is not None else Decimal("0")
        current_average_entry = current_row.average_entry_price if current_row is not None else None
        quantity_delta = (target_signed_quantity - current_quantity).quantize(Decimal("0.00000001"))
        if quantity_delta == 0:
            return None

        side = order_side_for_delta(quantity_delta).value
        slippage_bps = (
            self.settings.paper_spot_slippage_bps
            if signal.payload.market_type is MarketType.SPOT
            else self.settings.paper_futures_slippage_bps
        )
        fee_bps = (
            self.settings.paper_spot_fee_bps
            if signal.payload.market_type is MarketType.SPOT
            else self.settings.paper_futures_fee_bps
        )
        fill_price = apply_slippage(signal.payload.entry, side=side, slippage_bps=slippage_bps)
        gross_notional = (abs(quantity_delta) * fill_price).quantize(Decimal("0.00000001"))
        fee_paid = (gross_notional * fee_bps / Decimal("10000")).quantize(Decimal("0.00000001"))
        position_update = compute_position_update(
            current_quantity=current_quantity,
            current_average_entry=current_average_entry,
            fill_quantity_delta=quantity_delta,
            fill_price=fill_price,
        )
        filled_at = utc_now()

        order = self.repository.create_order(
            signal_id=signal.id,
            instrument_id=signal.instrument_id,
            strategy=signal.payload.strategy.value,
            market_type=signal.payload.market_type.value,
            interval=signal.payload.interval,
            side=side,
            status="filled",
            quantity=abs(quantity_delta),
            reference_price=signal.payload.entry,
            fill_price=fill_price,
            gross_notional=gross_notional,
            fee_paid=fee_paid,
            slippage_bps=slippage_bps,
            filled_at=filled_at,
        )
        fill = self.repository.create_fill(
            order_id=order.id,
            instrument_id=signal.instrument_id,
            side=side,
            quantity=abs(quantity_delta),
            fill_price=fill_price,
            gross_notional=gross_notional,
            fee_paid=fee_paid,
            realized_pnl_delta=position_update.realized_pnl_delta,
            filled_at=filled_at,
        )
        new_realized = (current_row.realized_pnl if current_row is not None else Decimal("0")) + position_update.realized_pnl_delta
        new_fees = (current_row.fees_paid if current_row is not None else Decimal("0")) + fee_paid
        self.repository.save_position(
            strategy=signal.payload.strategy.value,
            market_type=signal.payload.market_type.value,
            instrument_id=signal.instrument_id,
            interval=signal.payload.interval,
            quantity=position_update.quantity,
            average_entry_price=position_update.average_entry_price,
            realized_pnl=new_realized,
            fees_paid=new_fees,
            last_fill_price=fill_price,
            last_fill_at=filled_at,
        )
        self.repository.create_journal_entry(
            signal_id=signal.id,
            order_id=order.id,
            fill_id=fill.id,
            instrument_id=signal.instrument_id,
            strategy=signal.payload.strategy.value,
            action=position_update.action,
            direction=signal.payload.direction.value,
            quantity=abs(quantity_delta),
            fill_price=fill_price,
            fee_paid=fee_paid,
            realized_pnl_delta=position_update.realized_pnl_delta,
            position_quantity_after=position_update.quantity,
            event_time=filled_at,
            metadata_json={
                "regime": signal.payload.regime,
                "rr": str(signal.payload.rr),
                "sizing_hint": {
                    "notional_fraction": str(signal.payload.sizing_hint.notional_fraction),
                    "approved_notional_fraction": str(target_fraction),
                    "max_position_fraction": str(signal.payload.sizing_hint.max_position_fraction),
                    "risk_fraction": str(signal.payload.sizing_hint.risk_fraction),
                },
            },
        )
        return PaperBrokerExecutionResult(order_id=order.id, fill_id=fill.id, executed=True)

    def portfolio_summary(self) -> PortfolioSummary:
        positions = self.repository.list_positions()
        realized = Decimal("0")
        unrealized = Decimal("0")
        fees = Decimal("0")
        open_positions = 0
        for position, _instrument in positions:
            realized += position.realized_pnl
            fees += position.fees_paid
            if position.quantity != 0:
                open_positions += 1
                mark_price = self.repository.get_latest_mark_price(position.instrument_id, position.interval) or position.average_entry_price or Decimal("0")
                unrealized += signed_unrealized_pnl(position.quantity, position.average_entry_price, mark_price)
        net_pnl = realized + unrealized - fees
        equity = self.settings.paper_initial_capital + net_pnl
        return PortfolioSummary(
            initial_capital=self.settings.paper_initial_capital,
            realized_pnl=realized,
            unrealized_pnl=unrealized,
            fees_paid=fees,
            equity=equity,
            open_positions=open_positions,
        )
