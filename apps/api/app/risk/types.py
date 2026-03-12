from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class RiskDecisionStatus(str, Enum):
    APPROVED = "approved"
    RESIZED = "resized"
    REJECTED = "rejected"


@dataclass(frozen=True)
class RiskReason:
    code: str
    message: str
    metric: str
    value: float
    threshold: float
    comparison: str


@dataclass(frozen=True)
class RiskDecision:
    status: RiskDecisionStatus
    requested_notional_fraction: Decimal
    approved_notional_fraction: Decimal
    requested_quantity: Decimal
    approved_quantity: Decimal
    gross_exposure_after: Decimal
    symbol_exposure_after: Decimal
    strategy_exposure_after: Decimal
    correlation_bucket: str
    correlation_exposure_after: Decimal
    reasons: list[RiskReason] = field(default_factory=list)
    metadata: dict[str, object] = field(default_factory=dict)
