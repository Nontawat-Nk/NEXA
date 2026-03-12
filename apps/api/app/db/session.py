from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from time import perf_counter
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@dataclass(frozen=True)
class DatabaseStatusSnapshot:
    reachable: bool
    latency_ms: float | None = None
    migration_revision: str | None = None
    error: str | None = None


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    settings = get_settings()
    return create_engine(
        settings.database_url,
        future=True,
        pool_pre_ping=True,
        echo=settings.sqlalchemy_echo,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(
        bind=get_engine(),
        class_=Session,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


def get_db_session() -> Iterator[Session]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def db_session_context() -> Iterator[Session]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


def get_database_status() -> DatabaseStatusSnapshot:
    started = perf_counter()
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
            latency_ms = round((perf_counter() - started) * 1000.0, 2)

            try:
                revision = connection.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar_one_or_none()
            except SQLAlchemyError:
                revision = None

        return DatabaseStatusSnapshot(
            reachable=True,
            latency_ms=latency_ms,
            migration_revision=revision,
        )
    except SQLAlchemyError as exc:
        return DatabaseStatusSnapshot(
            reachable=False,
            error=str(exc.__class__.__name__),
        )


def dispose_engine() -> None:
    engine = get_engine()
    engine.dispose()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
