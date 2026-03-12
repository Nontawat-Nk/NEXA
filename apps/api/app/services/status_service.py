from __future__ import annotations

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import Settings
from app.db.session import DatabaseStatusSnapshot, db_session_context, get_database_status
from app.schemas.system import DatabaseStatusResponse, HealthResponse, RuntimeStateResponse, StatusResponse
from app.services.runtime_state import get_runtime_state, utc_now


def build_health_response(settings: Settings) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.service_name,
        version=settings.app_version,
        environment=settings.environment,
        trading_mode=settings.trading_mode,
        timestamp_utc=utc_now(),
    )


def _map_database_status(snapshot: DatabaseStatusSnapshot) -> DatabaseStatusResponse:
    return DatabaseStatusResponse(
        reachable=snapshot.reachable,
        latency_ms=snapshot.latency_ms,
        migration_revision=snapshot.migration_revision,
        error=snapshot.error,
    )


def build_status_response(settings: Settings) -> StatusResponse:
    database_status = get_database_status()
    runtime_state = None

    if database_status.reachable:
        try:
            with db_session_context() as session:
                record = get_runtime_state(session, settings.service_name)
                if record is not None:
                    runtime_state = RuntimeStateResponse(
                        service_name=record.service_name,
                        status=record.status,
                        process_started_at=record.process_started_at,
                        last_seen_at=record.last_seen_at,
                    )
        except SQLAlchemyError:
            runtime_state = None

    return StatusResponse(
        status="ok" if database_status.reachable else "degraded",
        service=settings.service_name,
        version=settings.app_version,
        environment=settings.environment,
        trading_mode=settings.trading_mode,
        timezone=settings.timezone,
        docs_enabled=settings.enable_docs,
        api_v1_prefix=settings.api_v1_prefix,
        timestamp_utc=utc_now(),
        database=_map_database_status(database_status),
        runtime=runtime_state,
    )
