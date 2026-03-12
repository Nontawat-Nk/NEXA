from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.db.models import (
    Exchange,
    FundingRateSnapshot,
    MarketInstrument,
    MarketTrade,
    OhlcvBar,
    OpenInterestSnapshot,
    OrderBookLevel,
    OrderBookSnapshot,
)
from app.market_data.types import (
    NormalizedFundingRate,
    NormalizedOhlcvBar,
    NormalizedOpenInterest,
    NormalizedOrderBookSnapshot,
    NormalizedSymbolMetadata,
    NormalizedTrade,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def map_symbol_metadata_to_row(exchange_id: int, payload: NormalizedSymbolMetadata) -> dict[str, object]:
    return {
        "exchange_id": exchange_id,
        "symbol": payload.symbol,
        "base_asset": payload.base_asset,
        "quote_asset": payload.quote_asset,
        "status": payload.status,
        "contract_type": payload.contract_type,
        "price_precision": payload.price_precision,
        "quantity_precision": payload.quantity_precision,
        "tick_size": payload.tick_size,
        "step_size": payload.step_size,
        "onboard_at": payload.onboard_at,
    }


def map_ohlcv_bar_to_row(instrument_id: int, payload: NormalizedOhlcvBar) -> dict[str, object]:
    return {
        "instrument_id": instrument_id,
        "interval": payload.interval,
        "open_time": payload.open_time,
        "close_time": payload.close_time,
        "open_price": payload.open_price,
        "high_price": payload.high_price,
        "low_price": payload.low_price,
        "close_price": payload.close_price,
        "volume": payload.volume,
        "quote_volume": payload.quote_volume,
        "trade_count": payload.trade_count,
        "taker_buy_base_volume": payload.taker_buy_base_volume,
        "taker_buy_quote_volume": payload.taker_buy_quote_volume,
        "is_closed": payload.is_closed,
        "source_event_time": payload.source_event_time,
    }


def map_trade_to_row(instrument_id: int, payload: NormalizedTrade) -> dict[str, object]:
    return {
        "instrument_id": instrument_id,
        "trade_id": payload.trade_id,
        "event_time": payload.event_time,
        "trade_time": payload.trade_time,
        "price": payload.price,
        "quantity": payload.quantity,
        "quote_quantity": payload.quote_quantity,
        "is_buyer_maker": payload.is_buyer_maker,
    }


def map_orderbook_snapshot_to_rows(
    instrument_id: int,
    payload: NormalizedOrderBookSnapshot,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    snapshot_row = {
        "instrument_id": instrument_id,
        "event_time": payload.event_time,
        "transaction_time": payload.transaction_time,
        "first_update_id": payload.first_update_id,
        "final_update_id": payload.final_update_id,
        "previous_final_update_id": payload.previous_final_update_id,
        "best_bid_price": payload.best_bid_price,
        "best_bid_quantity": payload.best_bid_quantity,
        "best_ask_price": payload.best_ask_price,
        "best_ask_quantity": payload.best_ask_quantity,
        "spread": payload.spread,
        "depth_levels": payload.depth_levels,
    }
    level_rows = [
        {
            "side": level.side,
            "level_index": level.level_index,
            "price": level.price,
            "quantity": level.quantity,
            "notional": level.notional,
        }
        for level in [*payload.bids, *payload.asks]
    ]
    return snapshot_row, level_rows


def map_funding_rate_to_row(instrument_id: int, payload: NormalizedFundingRate) -> dict[str, object]:
    return {
        "instrument_id": instrument_id,
        "funding_time": payload.funding_time,
        "funding_rate": payload.funding_rate,
        "mark_price": payload.mark_price,
    }


def map_open_interest_to_row(instrument_id: int, payload: NormalizedOpenInterest) -> dict[str, object]:
    return {
        "instrument_id": instrument_id,
        "period": payload.period,
        "snapshot_time": payload.snapshot_time,
        "open_interest": payload.open_interest,
        "open_interest_value": payload.open_interest_value,
    }


class MarketDataRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_exchange(self, code: str, name: str) -> int:
        statement = pg_insert(Exchange).values(code=code, name=name)
        statement = statement.on_conflict_do_update(
            index_elements=[Exchange.code],
            set_={"name": name, "updated_at": utc_now()},
        ).returning(Exchange.id)
        return int(self.session.execute(statement).scalar_one())

    def upsert_instruments(self, exchange_id: int, payloads: Iterable[NormalizedSymbolMetadata]) -> dict[str, int]:
        rows = [map_symbol_metadata_to_row(exchange_id, payload) for payload in payloads]
        if not rows:
            return {}
        statement = pg_insert(MarketInstrument).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[MarketInstrument.exchange_id, MarketInstrument.symbol],
            set_={
                "base_asset": statement.excluded.base_asset,
                "quote_asset": statement.excluded.quote_asset,
                "status": statement.excluded.status,
                "contract_type": statement.excluded.contract_type,
                "price_precision": statement.excluded.price_precision,
                "quantity_precision": statement.excluded.quantity_precision,
                "tick_size": statement.excluded.tick_size,
                "step_size": statement.excluded.step_size,
                "onboard_at": statement.excluded.onboard_at,
                "updated_at": utc_now(),
            },
        ).returning(MarketInstrument.id, MarketInstrument.symbol)
        results = self.session.execute(statement).all()
        return {symbol: instrument_id for instrument_id, symbol in results}

    def get_instrument_ids(self, exchange_id: int, symbols: Iterable[str]) -> dict[str, int]:
        requested = list(symbols)
        if not requested:
            return {}
        statement = select(MarketInstrument.symbol, MarketInstrument.id).where(
            MarketInstrument.exchange_id == exchange_id,
            MarketInstrument.symbol.in_(requested),
        )
        return {symbol: instrument_id for symbol, instrument_id in self.session.execute(statement).all()}

    def upsert_ohlcv_bars(self, instrument_id: int, payloads: Iterable[NormalizedOhlcvBar]) -> int:
        rows = [map_ohlcv_bar_to_row(instrument_id, payload) for payload in payloads]
        if not rows:
            return 0
        statement = pg_insert(OhlcvBar).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[OhlcvBar.instrument_id, OhlcvBar.interval, OhlcvBar.open_time],
            set_={
                "close_time": statement.excluded.close_time,
                "open_price": statement.excluded.open_price,
                "high_price": statement.excluded.high_price,
                "low_price": statement.excluded.low_price,
                "close_price": statement.excluded.close_price,
                "volume": statement.excluded.volume,
                "quote_volume": statement.excluded.quote_volume,
                "trade_count": statement.excluded.trade_count,
                "taker_buy_base_volume": statement.excluded.taker_buy_base_volume,
                "taker_buy_quote_volume": statement.excluded.taker_buy_quote_volume,
                "is_closed": statement.excluded.is_closed,
                "source_event_time": statement.excluded.source_event_time,
            },
        )
        self.session.execute(statement)
        return len(rows)

    def insert_trades(self, instrument_id: int, payloads: Iterable[NormalizedTrade]) -> int:
        rows = [map_trade_to_row(instrument_id, payload) for payload in payloads]
        if not rows:
            return 0
        statement = pg_insert(MarketTrade).values(rows)
        statement = statement.on_conflict_do_nothing(
            index_elements=[MarketTrade.instrument_id, MarketTrade.trade_id]
        )
        self.session.execute(statement)
        return len(rows)

    def upsert_order_book_snapshot(self, instrument_id: int, payload: NormalizedOrderBookSnapshot) -> int:
        snapshot_row, level_rows = map_orderbook_snapshot_to_rows(instrument_id, payload)
        statement = pg_insert(OrderBookSnapshot).values(snapshot_row)
        statement = statement.on_conflict_do_update(
            index_elements=[OrderBookSnapshot.instrument_id, OrderBookSnapshot.final_update_id],
            set_={
                "event_time": statement.excluded.event_time,
                "transaction_time": statement.excluded.transaction_time,
                "first_update_id": statement.excluded.first_update_id,
                "previous_final_update_id": statement.excluded.previous_final_update_id,
                "best_bid_price": statement.excluded.best_bid_price,
                "best_bid_quantity": statement.excluded.best_bid_quantity,
                "best_ask_price": statement.excluded.best_ask_price,
                "best_ask_quantity": statement.excluded.best_ask_quantity,
                "spread": statement.excluded.spread,
                "depth_levels": statement.excluded.depth_levels,
            },
        ).returning(OrderBookSnapshot.id)
        snapshot_id = int(self.session.execute(statement).scalar_one())
        self.session.execute(delete(OrderBookLevel).where(OrderBookLevel.snapshot_id == snapshot_id))
        if level_rows:
            level_statement = pg_insert(OrderBookLevel).values(
                [{"snapshot_id": snapshot_id, **level_row} for level_row in level_rows]
            )
            level_statement = level_statement.on_conflict_do_update(
                index_elements=[OrderBookLevel.snapshot_id, OrderBookLevel.side, OrderBookLevel.level_index],
                set_={
                    "price": level_statement.excluded.price,
                    "quantity": level_statement.excluded.quantity,
                    "notional": level_statement.excluded.notional,
                },
            )
            self.session.execute(level_statement)
        return 1

    def upsert_funding_rates(self, instrument_id: int, payloads: Iterable[NormalizedFundingRate]) -> int:
        rows = [map_funding_rate_to_row(instrument_id, payload) for payload in payloads]
        if not rows:
            return 0
        statement = pg_insert(FundingRateSnapshot).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[FundingRateSnapshot.instrument_id, FundingRateSnapshot.funding_time],
            set_={
                "funding_rate": statement.excluded.funding_rate,
                "mark_price": statement.excluded.mark_price,
            },
        )
        self.session.execute(statement)
        return len(rows)

    def upsert_open_interest_snapshots(self, instrument_id: int, payloads: Iterable[NormalizedOpenInterest]) -> int:
        rows = [map_open_interest_to_row(instrument_id, payload) for payload in payloads]
        if not rows:
            return 0
        statement = pg_insert(OpenInterestSnapshot).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[
                OpenInterestSnapshot.instrument_id,
                OpenInterestSnapshot.period,
                OpenInterestSnapshot.snapshot_time,
            ],
            set_={
                "open_interest": statement.excluded.open_interest,
                "open_interest_value": statement.excluded.open_interest_value,
            },
        )
        self.session.execute(statement)
        return len(rows)
