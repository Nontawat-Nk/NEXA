from __future__ import annotations

import argparse
import asyncio
import logging
from datetime import datetime, timezone

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.market_data.adapters.binance import BinanceFuturesAdapter
from app.market_data.backfill import run_backfill


logger = logging.getLogger(__name__)


def parse_datetime_arg(value: str | None) -> datetime | None:
    if value in (None, ""):
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Backfill Binance futures market data into Postgres.")
    parser.add_argument("--symbols", default=None, help="Comma-separated symbols. Defaults to MARKET_DATA_SYMBOLS.")
    parser.add_argument("--intervals", default=None, help="Comma-separated intervals. Defaults to MARKET_DATA_INTERVALS.")
    parser.add_argument("--start-time", default=None, help="UTC ISO8601 start time, for example 2026-03-01T00:00:00Z.")
    parser.add_argument("--end-time", default=None, help="UTC ISO8601 end time.")
    parser.add_argument("--ohlcv-page-limit", type=int, default=1000, help="REST page size for OHLCV backfill.")
    parser.add_argument("--sync-funding", action="store_true", help="Also backfill recent funding-rate rows.")
    parser.add_argument("--sync-open-interest", action="store_true", help="Also backfill recent open-interest rows.")
    parser.add_argument("--derivatives-limit", type=int, default=100, help="Funding/open-interest page size.")
    return parser


async def async_main() -> None:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    settings = get_settings()
    symbols = [item.strip().upper() for item in (args.symbols.split(",") if args.symbols else settings.market_data_symbols) if item.strip()]
    intervals = [item.strip() for item in (args.intervals.split(",") if args.intervals else settings.market_data_intervals) if item.strip()]

    async with BinanceFuturesAdapter(settings) as adapter:
        results = await run_backfill(
            adapter,
            settings,
            symbols=symbols,
            intervals=intervals,
            start_time=parse_datetime_arg(args.start_time),
            end_time=parse_datetime_arg(args.end_time),
            ohlcv_page_limit=args.ohlcv_page_limit,
            sync_funding=args.sync_funding,
            sync_open_interest=args.sync_open_interest,
            derivatives_limit=args.derivatives_limit,
        )
    logger.info("backfill completed: %s", results)


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
