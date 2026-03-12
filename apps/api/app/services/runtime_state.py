from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import ServiceRuntimeState


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def get_runtime_state(session: Session, service_name: str) -> ServiceRuntimeState | None:
    return session.get(ServiceRuntimeState, service_name)


def upsert_runtime_state(
    session: Session,
    settings: Settings,
    process_started_at: datetime,
    status: str,
    details: dict[str, object] | None = None,
) -> ServiceRuntimeState:
    record = get_runtime_state(session, settings.service_name)
    if record is None:
        record = ServiceRuntimeState(
            service_name=settings.service_name,
            environment=settings.environment.value,
            trading_mode=settings.trading_mode.value,
            status=status,
            process_started_at=process_started_at,
            last_seen_at=utc_now(),
            details=details or {},
        )
        session.add(record)
        return record

    record.environment = settings.environment.value
    record.trading_mode = settings.trading_mode.value
    record.status = status
    record.process_started_at = process_started_at
    record.last_seen_at = utc_now()
    record.details = details or {}
    return record
