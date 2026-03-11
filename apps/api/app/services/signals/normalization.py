from __future__ import annotations

from typing import Iterable, Sequence


def clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def normalize_ratio(value: float, lower: float, upper: float) -> float:
    if upper == lower:
        return 50.0
    scaled = ((value - lower) / (upper - lower)) * 100.0
    return clamp(scaled)


def percentile_rank(value: float, population: Sequence[float]) -> float:
    if not population:
        return 50.0
    less_or_equal = sum(1 for item in population if item <= value)
    return clamp((less_or_equal / float(len(population))) * 100.0)


def average(values: Iterable[float]) -> float:
    items = list(values)
    if not items:
        return 0.0
    return sum(items) / float(len(items))

