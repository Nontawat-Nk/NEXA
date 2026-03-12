from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import MarketInstrument, RiskEvent
from app.risk.types import RiskDecision
from app.trading.types import PersistedStrategySignal


class RiskRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def save_event(self, signal: PersistedStrategySignal, decision: RiskDecision) -> RiskEvent:
        event = self.get_event_for_signal(signal.id)
        if event is None:
            event = RiskEvent(signal_id=signal.id, instrument_id=signal.instrument_id)
            self.session.add(event)

        event.instrument_id = signal.instrument_id
        event.strategy = signal.payload.strategy.value
        event.market_type = signal.payload.market_type.value
        event.interval = signal.payload.interval
        event.decision = decision.status.value
        event.requested_notional_fraction = decision.requested_notional_fraction
        event.approved_notional_fraction = decision.approved_notional_fraction
        event.requested_quantity = decision.requested_quantity
        event.approved_quantity = decision.approved_quantity
        event.gross_exposure_after = decision.gross_exposure_after
        event.symbol_exposure_after = decision.symbol_exposure_after
        event.strategy_exposure_after = decision.strategy_exposure_after
        event.correlation_bucket = decision.correlation_bucket
        event.correlation_exposure_after = decision.correlation_exposure_after
        event.reasons = [
            {
                "code": reason.code,
                "message": reason.message,
                "metric": reason.metric,
                "value": reason.value,
                "threshold": reason.threshold,
                "comparison": reason.comparison,
            }
            for reason in decision.reasons
        ]
        event.metadata_json = decision.metadata
        self.session.flush()
        return event

    def get_event_for_signal(self, signal_id: int) -> RiskEvent | None:
        statement = select(RiskEvent).where(RiskEvent.signal_id == signal_id).limit(1)
        return self.session.execute(statement).scalars().one_or_none()

    def list_events(self, *, limit: int = 100, decision: str | None = None) -> list[tuple[RiskEvent, MarketInstrument]]:
        statement = (
            select(RiskEvent, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == RiskEvent.instrument_id)
            .order_by(desc(RiskEvent.event_time), desc(RiskEvent.id))
            .limit(limit)
        )
        if decision is not None:
            statement = statement.where(RiskEvent.decision == decision)
        rows = self.session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]
