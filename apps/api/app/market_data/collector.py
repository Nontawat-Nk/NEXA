from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from app.core.config import Settings
from app.market_data.adapters.base import ExchangeAdapter
from app.market_data.backoff import ExponentialBackoff
from app.market_data.cache import LatestSnapshotCache
from app.market_data.deduplication import FailureCounter, StreamDeduplicator
from app.market_data.persistence import (
    persist_funding_rates,
    persist_ohlcv_bars,
    persist_open_interest,
    persist_order_book_snapshot,
    persist_trades,
    sync_symbol_metadata,
)
from app.market_data.streams import parse_stream_message
from app.market_data.types import StreamKind


logger = logging.getLogger(__name__)


async def run_live_collection(
    adapter: ExchangeAdapter,
    settings: Settings,
    *,
    symbols: Sequence[str],
    intervals: Sequence[str],
    depth_levels: int,
    depth_speed_ms: int,
) -> None:
    catalog = await sync_symbol_metadata(adapter, settings, symbols)
    cache = LatestSnapshotCache(settings.redis_url, settings.market_data_cache_ttl_seconds)
    await cache.connect()
    deduplicator = StreamDeduplicator()

    try:
        async with asyncio.TaskGroup() as task_group:
            task_group.create_task(
                stream_market_data_loop(
                    adapter,
                    settings,
                    cache=cache,
                    catalog=catalog,
                    deduplicator=deduplicator,
                    symbols=symbols,
                    intervals=intervals,
                    depth_levels=depth_levels,
                    depth_speed_ms=depth_speed_ms,
                )
            )
            task_group.create_task(poll_funding_rates_loop(adapter, settings, cache=cache, catalog=catalog, symbols=symbols))
            task_group.create_task(poll_open_interest_loop(adapter, settings, cache=cache, catalog=catalog, symbols=symbols))
    finally:
        await cache.close()


async def stream_market_data_loop(
    adapter: ExchangeAdapter,
    settings: Settings,
    *,
    cache: LatestSnapshotCache,
    catalog,
    deduplicator: StreamDeduplicator,
    symbols: Sequence[str],
    intervals: Sequence[str],
    depth_levels: int,
    depth_speed_ms: int,
) -> None:
    backoff = ExponentialBackoff(
        initial_seconds=settings.market_data_reconnect_initial_seconds,
        max_seconds=settings.market_data_reconnect_max_seconds,
    )
    failures = FailureCounter()

    while True:
        try:
            logger.info("market-data stream connecting")
            async for message in adapter.stream_market_data(
                symbols=symbols,
                intervals=intervals,
                depth_levels=depth_levels,
                depth_speed_ms=depth_speed_ms,
            ):
                failures.reset("stream")
                backoff.reset()
                try:
                    stream_kind, payload = parse_stream_message(message)
                except Exception as exc:
                    logger.warning("market-data payload validation failed for %s: %s", message.stream, exc)
                    continue

                if stream_kind is StreamKind.TRADE:
                    if not deduplicator.should_accept_trade(payload.symbol, payload.trade_id):
                        continue
                    persist_trades(catalog, [payload])
                    await cache.set_latest_trade(settings.market_data_exchange_code, payload)
                elif stream_kind is StreamKind.KLINE:
                    persist_ohlcv_bars(catalog, [payload])
                    await cache.set_latest_kline(settings.market_data_exchange_code, payload)
                elif stream_kind is StreamKind.ORDER_BOOK:
                    if not deduplicator.should_accept_order_book(payload.symbol, payload.final_update_id):
                        continue
                    persist_order_book_snapshot(catalog, payload)
                    await cache.set_latest_order_book(settings.market_data_exchange_code, payload)

            raise ConnectionError("market-data stream closed")
        except asyncio.CancelledError:
            logger.info("market-data stream cancelled")
            raise
        except Exception as exc:
            count = failures.increment("stream")
            delay = backoff.next_delay()
            logger.warning(
                "market-data stream failure #%s: %s; reconnecting in %.1fs",
                count,
                exc,
                delay,
            )
            await asyncio.sleep(delay)


async def poll_funding_rates_loop(adapter: ExchangeAdapter, settings: Settings, *, cache: LatestSnapshotCache, catalog, symbols: Sequence[str]) -> None:
    failures = FailureCounter()
    while True:
        try:
            for symbol in symbols:
                rows = await adapter.fetch_funding_rates(symbol, limit=1)
                if not rows:
                    continue
                persist_funding_rates(catalog, rows)
                await cache.set_latest_funding_rate(settings.market_data_exchange_code, rows[-1])
            failures.reset("funding")
            logger.info("funding-rate poll completed for %s symbols", len(symbols))
        except asyncio.CancelledError:
            logger.info("funding-rate poll cancelled")
            raise
        except Exception as exc:
            count = failures.increment("funding")
            logger.warning("funding-rate poll failure #%s: %s", count, exc)

        await asyncio.sleep(settings.market_data_funding_poll_seconds)


async def poll_open_interest_loop(
    adapter: ExchangeAdapter,
    settings: Settings,
    *,
    cache: LatestSnapshotCache,
    catalog,
    symbols: Sequence[str],
) -> None:
    failures = FailureCounter()
    while True:
        try:
            for symbol in symbols:
                rows = await adapter.fetch_open_interest(
                    symbol,
                    period=settings.market_data_open_interest_period,
                    limit=1,
                )
                if not rows:
                    continue
                persist_open_interest(catalog, rows)
                await cache.set_latest_open_interest(settings.market_data_exchange_code, rows[-1])
            failures.reset("open_interest")
            logger.info("open-interest poll completed for %s symbols", len(symbols))
        except asyncio.CancelledError:
            logger.info("open-interest poll cancelled")
            raise
        except Exception as exc:
            count = failures.increment("open_interest")
            logger.warning("open-interest poll failure #%s: %s", count, exc)

        await asyncio.sleep(settings.market_data_open_interest_poll_seconds)
