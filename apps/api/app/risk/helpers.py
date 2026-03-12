from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from app.trading.helpers import decimal_from_float


CORRELATION_BUCKET_MAP = {
    "BTCUSDT": "majors",
    "ETHUSDT": "majors",
    "SOLUSDT": "high_beta_alts",
    "AVAXUSDT": "high_beta_alts",
    "ARBUSDT": "eth_beta",
    "OPUSDT": "eth_beta",
    "SUIUSDT": "high_beta_alts",
    "APTUSDT": "high_beta_alts",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def correlation_bucket_for_symbol(symbol: str) -> str:
    return CORRELATION_BUCKET_MAP.get(symbol.upper(), symbol.upper())


def interval_to_seconds(interval: str) -> int:
    unit = interval[-1].lower()
    value = int(interval[:-1])
    if unit == "m":
        return value * 60
    if unit == "h":
        return value * 3600
    if unit == "d":
        return value * 86400
    raise ValueError(f"unsupported interval: {interval}")


def quantize_fraction(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.00000001"))


def quantize_quantity(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.00000001"))


def exposure_fraction(notional: Decimal, equity: Decimal) -> Decimal:
    if equity <= 0:
        return Decimal("0")
    return quantize_fraction(notional / equity)
