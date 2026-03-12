from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.risk.helpers import quantize_fraction
from app.risk.types import RiskReason


@dataclass(frozen=True)
class AllocationBound:
    code: str
    message: str
    metric: str
    value: Decimal
    threshold: Decimal
    comparison: str
    limit_fraction: Decimal


def apply_fraction_bounds(
    requested_fraction: Decimal,
    bounds: list[AllocationBound],
) -> tuple[Decimal, list[RiskReason]]:
    approved_fraction = quantize_fraction(max(requested_fraction, Decimal("0")))
    reasons: list[RiskReason] = []

    for bound in bounds:
        normalized_limit = quantize_fraction(max(bound.limit_fraction, Decimal("0")))
        if normalized_limit >= approved_fraction:
            continue
        approved_fraction = normalized_limit
        reasons.append(
            RiskReason(
                code=bound.code,
                message=bound.message,
                metric=bound.metric,
                value=float(bound.value),
                threshold=float(bound.threshold),
                comparison=bound.comparison,
            )
        )

    return approved_fraction, reasons
