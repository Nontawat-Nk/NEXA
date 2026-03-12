from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.repositories.risk import RiskRepository
from app.risk.types import RiskDecisionStatus
from app.schemas.risk import RiskEventResponse, RiskReasonResponse


def build_risk_events_response(
    session: Session,
    *,
    limit: int = 100,
    decision: RiskDecisionStatus | None = None,
) -> list[RiskEventResponse]:
    repository = RiskRepository(session)
    rows = repository.list_events(limit=limit, decision=decision.value if decision is not None else None)
    return [
        RiskEventResponse(
            signal_id=event.signal_id,
            strategy=event.strategy,
            symbol=instrument.symbol,
            market_type=event.market_type,
            interval=event.interval,
            decision=event.decision,
            requested_notional_fraction=event.requested_notional_fraction,
            approved_notional_fraction=event.approved_notional_fraction,
            requested_quantity=event.requested_quantity,
            approved_quantity=event.approved_quantity,
            gross_exposure_after=event.gross_exposure_after,
            symbol_exposure_after=event.symbol_exposure_after,
            strategy_exposure_after=event.strategy_exposure_after,
            correlation_bucket=event.correlation_bucket,
            correlation_exposure_after=event.correlation_exposure_after,
            reasons=[
                RiskReasonResponse(
                    code=reason["code"],
                    message=reason["message"],
                    metric=reason["metric"],
                    value=float(reason["value"]),
                    threshold=float(reason["threshold"]),
                    comparison=reason["comparison"],
                )
                for reason in event.reasons
            ],
            metadata={key: str(value) for key, value in event.metadata_json.items()},
            event_time=event.event_time,
        )
        for event, instrument in rows
    ]
