from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from app.trading.types import OrderSide, SignalDirection


def decimal_from_float(value: float | int | Decimal | None, places: int = 8) -> Decimal | None:
    if value is None:
        return None
    quantum = Decimal("1").scaleb(-places)
    return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def score_to_decimal(value: float) -> Decimal:
    return decimal_from_float(clamp(value, 0.0, 1.0), places=8) or Decimal("0")


def order_side_for_delta(quantity_delta: Decimal) -> OrderSide:
    return OrderSide.BUY if quantity_delta > 0 else OrderSide.SELL


def signed_quantity_for_direction(direction: SignalDirection, quantity: Decimal) -> Decimal:
    return quantity if direction is SignalDirection.LONG else -quantity


def risk_reward(entry: Decimal, stop: Decimal, target: Decimal) -> Decimal:
    risk = abs(entry - stop)
    if risk == 0:
        return Decimal("0")
    reward = abs(target - entry)
    return (reward / risk).quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)


def signed_unrealized_pnl(quantity: Decimal, average_entry_price: Decimal | None, mark_price: Decimal) -> Decimal:
    if quantity == 0 or average_entry_price is None:
        return Decimal("0")
    if quantity > 0:
        return (mark_price - average_entry_price) * quantity
    return (average_entry_price - mark_price) * abs(quantity)
