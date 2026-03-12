from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from math import exp, log, sqrt
from statistics import mean, pstdev
from typing import Iterable, Sequence


def average(values: Iterable[float]) -> float:
    values_list = list(values)
    if not values_list:
        return 0.0
    return float(mean(values_list))


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def safe_ratio(numerator: float, denominator: float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def pct_change(current: float, previous: float) -> float | None:
    ratio = safe_ratio(current - previous, previous)
    return None if ratio is None else ratio * 100.0


def bps_change(current: float, previous: float) -> float | None:
    ratio = safe_ratio(current - previous, previous)
    return None if ratio is None else ratio * 10_000.0


def simple_moving_average(values: Sequence[float], window: int) -> float | None:
    if len(values) < window:
        return None
    return average(values[-window:])


def exponential_moving_average(values: Sequence[float], window: int) -> float | None:
    if len(values) < window:
        return None
    multiplier = 2.0 / (window + 1.0)
    ema = average(values[:window])
    for value in values[window:]:
        ema = ((value - ema) * multiplier) + ema
    return float(ema)


def true_range(high_price: float, low_price: float, previous_close: float) -> float:
    return max(high_price - low_price, abs(high_price - previous_close), abs(low_price - previous_close))


def realized_volatility(closes: Sequence[float], window: int) -> float | None:
    if len(closes) < window + 1:
        return None
    returns = [log(closes[index] / closes[index - 1]) for index in range(len(closes) - window, len(closes))]
    if len(returns) < 2:
        return None
    return float(pstdev(returns) * sqrt(window))


def normalized_score(value: float | None, lower: float, upper: float, neutral: float = 0.5) -> float:
    if value is None:
        return neutral
    if upper == lower:
        return neutral
    return clamp((value - lower) / (upper - lower), 0.0, 1.0)


def logistic_score(value: float, scale: float = 1.0) -> float:
    if scale == 0:
        return 0.5
    return 1.0 / (1.0 + exp(-(value / scale)))


def to_decimal(value: float | None, places: int = 10) -> Decimal | None:
    if value is None:
        return None
    quantum = Decimal("1").scaleb(-places)
    return Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP)
