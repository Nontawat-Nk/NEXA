from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.session import db_session_context, dispose_engine
from app.services.runtime_state import upsert_runtime_state


configure_logging()
logger = logging.getLogger(__name__)
PROCESS_STARTED_AT = datetime.now(timezone.utc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    try:
        with db_session_context() as session:
            upsert_runtime_state(
                session=session,
                settings=settings,
                process_started_at=PROCESS_STARTED_AT,
                status="running",
                details={"docs_enabled": settings.enable_docs},
            )
            session.commit()
    except Exception as exc:  # pragma: no cover - defensive startup logging
        logger.warning("runtime-state unavailable during startup: %s", exc)

    try:
        yield
    finally:
        try:
            with db_session_context() as session:
                upsert_runtime_state(
                    session=session,
                    settings=settings,
                    process_started_at=PROCESS_STARTED_AT,
                    status="stopping",
                    details={"docs_enabled": settings.enable_docs},
                )
                session.commit()
        except Exception as exc:  # pragma: no cover - defensive shutdown logging
            logger.warning("runtime-state unavailable during shutdown: %s", exc)
        dispose_engine()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        docs_url="/docs" if settings.enable_docs else None,
        redoc_url="/redoc" if settings.enable_docs else None,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router)
    return app


app = create_app()
