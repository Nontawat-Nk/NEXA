from __future__ import annotations

import argparse
import asyncio

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.market_data.adapters.binance import BinanceFuturesAdapter
from app.market_data.collector import run_live_collection


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run live Binance futures market data ingestion.")
    parser.add_argument("--symbols", default=None, help="Comma-separated symbols. Defaults to MARKET_DATA_SYMBOLS.")
    parser.add_argument("--intervals", default=None, help="Comma-separated intervals. Defaults to MARKET_DATA_INTERVALS.")
    parser.add_argument("--depth-levels", type=int, default=None, help="Depth levels for partial order book streams.")
    parser.add_argument("--depth-speed-ms", type=int, default=None, help="Depth stream speed in milliseconds.")
    return parser


async def async_main() -> None:
    configure_logging()
    parser = build_parser()
    args = parser.parse_args()
    settings = get_settings()
    symbols = [item.strip().upper() for item in (args.symbols.split(",") if args.symbols else settings.market_data_symbols) if item.strip()]
    intervals = [item.strip() for item in (args.intervals.split(",") if args.intervals else settings.market_data_intervals) if item.strip()]
    depth_levels = args.depth_levels or settings.market_data_depth_levels
    depth_speed_ms = args.depth_speed_ms or settings.market_data_depth_update_speed_ms

    async with BinanceFuturesAdapter(settings) as adapter:
        await run_live_collection(
            adapter,
            settings,
            symbols=symbols,
            intervals=intervals,
            depth_levels=depth_levels,
            depth_speed_ms=depth_speed_ms,
        )


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
