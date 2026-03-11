from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from worker_app.config import get_settings
from worker_app.jobs import ingest_capital_flow, ingest_market_core, recompute_hot_signals, refresh_views


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.worker_log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


async def run() -> None:
    configure_logging()
    scheduler = AsyncIOScheduler()
    scheduler.add_job(ingest_market_core, "interval", seconds=10, id="market-core")
    scheduler.add_job(recompute_hot_signals, "interval", minutes=1, id="signals-hot")
    scheduler.add_job(ingest_capital_flow, "interval", minutes=15, id="capital-flow")
    scheduler.add_job(refresh_views, "interval", minutes=5, id="views")
    scheduler.start()
    logging.getLogger("worker").info("worker-started at=%s", datetime.utcnow().isoformat())

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, asyncio.CancelledError):
        scheduler.shutdown(wait=False)


if __name__ == "__main__":
    asyncio.run(run())
