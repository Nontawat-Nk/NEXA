from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.core.config import Environment, TradingMode


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    environment: Environment
    trading_mode: TradingMode
    timestamp_utc: datetime


class DatabaseStatusResponse(BaseModel):
    reachable: bool
    latency_ms: float | None = None
    migration_revision: str | None = None
    error: str | None = None


class RuntimeStateResponse(BaseModel):
    service_name: str
    status: str
    process_started_at: datetime
    last_seen_at: datetime


class StatusResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: Environment
    trading_mode: TradingMode
    timezone: Literal["UTC"]
    docs_enabled: bool
    api_v1_prefix: str
    timestamp_utc: datetime
    database: DatabaseStatusResponse
    runtime: RuntimeStateResponse | None = None
