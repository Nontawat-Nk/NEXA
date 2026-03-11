from __future__ import annotations

import logging
from typing import Any, Dict

import httpx

from worker_app.config import get_settings


logger = logging.getLogger("worker.jobs")


async def _fetch_json(path: str) -> Dict[str, Any]:
    settings = get_settings()
    url = f"{settings.api_base_url.rstrip('/')}{path}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


async def ingest_market_core() -> None:
    overview = await _fetch_json("/api/v1/market/overview")
    logger.info("market-core-refresh regime=%s assets=%s", overview["regime"]["regime"], len(overview["assets"]))


async def ingest_capital_flow() -> None:
    capital = await _fetch_json("/api/v1/market/capital-flow")
    logger.info("capital-flow-refresh chains=%s narratives=%s", len(capital["chains"]), len(capital["narratives"]))


async def recompute_hot_signals() -> None:
    radar = await _fetch_json("/api/v1/market/radar")
    top = radar["opportunities"][0]["symbol"] if radar["opportunities"] else "none"
    logger.info("signal-refresh top_opportunity=%s clusters=%s", top, len(radar["liquidation_clusters"]))


async def refresh_views() -> None:
    logger.info("materialized-view-refresh placeholder=run infra/sql/views/refresh_views.sql via DB job")

