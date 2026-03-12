from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Sequence

from app.core.config import Settings
from app.market_data.adapters.base import ExchangeAdapter
from app.market_data.persistence import (
    InstrumentCatalog,
    persist_funding_rates,
    persist_ohlcv_bars,
    persist_open_interest,
    sync_symbol_metadata,
)


logger = logging.getLogger(__name__)


async def run_backfill(
    adapter: ExchangeAdapter,
    settings: Settings,
    *,
    symbols: Sequence[str],
    intervals: Sequence[str],
    start_time: datetime | None,
    end_time: datetime | None,
    ohlcv_page_limit: int,
    sync_funding: bool,
    sync_open_interest: bool,
    derivatives_limit: int,
) -> dict[str, int]:
    catalog = await sync_symbol_metadata(adapter, settings, symbols)
    results = {"metadata": len(catalog.instrument_ids), "ohlcv_bars": 0, "funding_rates": 0, "open_interest": 0}

    for symbol in symbols:
        for interval in intervals:
            results["ohlcv_bars"] += await backfill_ohlcv_symbol(
                adapter,
                catalog,
                symbol=symbol,
                interval=interval,
                start_time=start_time,
                end_time=end_time,
                page_limit=ohlcv_page_limit,
            )

        if sync_funding:
            funding_rows = await adapter.fetch_funding_rates(
                symbol,
                start_time=start_time,
                end_time=end_time,
                limit=derivatives_limit,
            )
            results["funding_rates"] += persist_funding_rates(catalog, funding_rows)

        if sync_open_interest:
            open_interest_rows = await adapter.fetch_open_interest(
                symbol,
                period=settings.market_data_open_interest_period,
                limit=derivatives_limit,
            )
            results["open_interest"] += persist_open_interest(catalog, open_interest_rows)

    return results


async def backfill_ohlcv_symbol(
    adapter: ExchangeAdapter,
    catalog: InstrumentCatalog,
    *,
    symbol: str,
    interval: str,
    start_time: datetime | None,
    end_time: datetime | None,
    page_limit: int,
) -> int:
    written = 0
    cursor = start_time

    while True:
        bars = await adapter.fetch_historical_ohlcv(
            symbol,
            interval,
            start_time=cursor,
            end_time=end_time,
            limit=page_limit,
        )
        if not bars:
            break
        written += persist_ohlcv_bars(catalog, bars)
        logger.info("backfilled %s bars for %s %s", len(bars), symbol.upper(), interval)

        if start_time is None or len(bars) < page_limit:
            break

        next_cursor = bars[-1].close_time + timedelta(milliseconds=1)
        if cursor is not None and next_cursor <= cursor:
            break
        if end_time is not None and next_cursor > end_time:
            break
        cursor = next_cursor

    return written
