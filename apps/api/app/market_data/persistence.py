from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Iterable

from app.core.config import Settings
from app.db.repositories.market_data import MarketDataRepository
from app.db.session import db_session_context
from app.market_data.adapters.base import ExchangeAdapter
from app.market_data.types import (
    NormalizedFundingRate,
    NormalizedOhlcvBar,
    NormalizedOpenInterest,
    NormalizedOrderBookSnapshot,
    NormalizedTrade,
)


@dataclass(frozen=True)
class InstrumentCatalog:
    exchange_id: int
    instrument_ids: dict[str, int]

    def instrument_id_for(self, symbol: str) -> int:
        try:
            return self.instrument_ids[symbol.upper()]
        except KeyError as exc:
            raise KeyError(f"missing instrument id for symbol {symbol}") from exc


async def sync_symbol_metadata(
    adapter: ExchangeAdapter,
    settings: Settings,
    symbols: Iterable[str],
) -> InstrumentCatalog:
    metadata = await adapter.fetch_symbol_metadata(list(symbols))
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        exchange_id = repository.upsert_exchange(settings.market_data_exchange_code, settings.market_data_exchange_name)
        instrument_ids = repository.upsert_instruments(exchange_id, metadata)
        session.commit()
    return InstrumentCatalog(exchange_id=exchange_id, instrument_ids=instrument_ids)


def persist_ohlcv_bars(catalog: InstrumentCatalog, payloads: Iterable[NormalizedOhlcvBar]) -> int:
    grouped: dict[str, list[NormalizedOhlcvBar]] = defaultdict(list)
    for payload in payloads:
        grouped[payload.symbol].append(payload)
    if not grouped:
        return 0
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        written = 0
        for symbol, bars in grouped.items():
            written += repository.upsert_ohlcv_bars(catalog.instrument_id_for(symbol), bars)
        session.commit()
        return written


def persist_trades(catalog: InstrumentCatalog, payloads: Iterable[NormalizedTrade]) -> int:
    grouped: dict[str, list[NormalizedTrade]] = defaultdict(list)
    for payload in payloads:
        grouped[payload.symbol].append(payload)
    if not grouped:
        return 0
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        written = 0
        for symbol, trades in grouped.items():
            written += repository.insert_trades(catalog.instrument_id_for(symbol), trades)
        session.commit()
        return written


def persist_order_book_snapshot(catalog: InstrumentCatalog, payload: NormalizedOrderBookSnapshot) -> int:
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        written = repository.upsert_order_book_snapshot(catalog.instrument_id_for(payload.symbol), payload)
        session.commit()
        return written


def persist_funding_rates(catalog: InstrumentCatalog, payloads: Iterable[NormalizedFundingRate]) -> int:
    grouped: dict[str, list[NormalizedFundingRate]] = defaultdict(list)
    for payload in payloads:
        grouped[payload.symbol].append(payload)
    if not grouped:
        return 0
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        written = 0
        for symbol, funding_rates in grouped.items():
            written += repository.upsert_funding_rates(catalog.instrument_id_for(symbol), funding_rates)
        session.commit()
        return written


def persist_open_interest(catalog: InstrumentCatalog, payloads: Iterable[NormalizedOpenInterest]) -> int:
    grouped: dict[str, list[NormalizedOpenInterest]] = defaultdict(list)
    for payload in payloads:
        grouped[payload.symbol].append(payload)
    if not grouped:
        return 0
    with db_session_context() as session:
        repository = MarketDataRepository(session)
        written = 0
        for symbol, open_interest_rows in grouped.items():
            written += repository.upsert_open_interest_snapshots(catalog.instrument_id_for(symbol), open_interest_rows)
        session.commit()
        return written
