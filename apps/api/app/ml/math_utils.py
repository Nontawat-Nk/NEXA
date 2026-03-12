from __future__ import annotations

import math


def clamp(value: float, lower: float, upper: float) -> float:
    return min(max(value, lower), upper)


def sigmoid(value: float) -> float:
    if value >= 0:
        exponent = math.exp(-value)
        return 1.0 / (1.0 + exponent)
    exponent = math.exp(value)
    return exponent / (1.0 + exponent)


def safe_log(value: float) -> float:
    return math.log(max(min(value, 1.0 - 1e-12), 1e-12))


def mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def variance(values: list[float], mean_value: float | None = None) -> float:
    if len(values) < 2:
        return 0.0
    average = mean(values) if mean_value is None else mean_value
    return sum((value - average) ** 2 for value in values) / len(values)


def standard_deviation(values: list[float], mean_value: float | None = None) -> float:
    return math.sqrt(variance(values, mean_value))
