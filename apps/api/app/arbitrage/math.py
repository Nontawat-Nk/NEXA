from __future__ import annotations

from decimal import Decimal


ZERO = Decimal("0")
TEN_THOUSAND = Decimal("10000")


def bps_to_fraction(value_bps: Decimal) -> Decimal:
    return value_bps / TEN_THOUSAND


def fee_adjusted_spread_bps(
    *,
    buy_price: Decimal,
    sell_price: Decimal,
    fee_bps: Decimal,
    slippage_bps: Decimal,
) -> tuple[Decimal, Decimal]:
    if buy_price <= ZERO or sell_price <= ZERO:
        return ZERO, ZERO
    gross_edge_bps = ((sell_price / buy_price) - Decimal("1")) * TEN_THOUSAND
    net_edge_bps = gross_edge_bps - fee_bps - slippage_bps
    return quantize_bps(gross_edge_bps), quantize_bps(net_edge_bps)


def funding_edge_bps(*, funding_rate: Decimal, horizon_hours: Decimal) -> Decimal:
    if horizon_hours <= ZERO:
        return ZERO
    funding_windows = horizon_hours / Decimal("8")
    return quantize_bps(funding_rate * TEN_THOUSAND * funding_windows)


def adverse_conversion_rate(*, price: Decimal, fee_bps: Decimal, slippage_bps: Decimal, invert: bool) -> Decimal:
    if price <= ZERO:
        return ZERO
    haircut = Decimal("1") - bps_to_fraction(fee_bps + slippage_bps)
    if invert:
        return (Decimal("1") / price) * haircut
    return price * haircut


def estimated_profit_quote(*, notional: Decimal, net_edge_bps: Decimal) -> Decimal:
    return quantize_quote(notional * net_edge_bps / TEN_THOUSAND)


def quantize_bps(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.00000001"))


def quantize_quote(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.00000001"))
