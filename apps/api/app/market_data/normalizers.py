from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Mapping, Sequence

from app.market_data.binance_schemas import (
    BinanceDepthEvent,
    BinanceFundingRatePayload,
    BinanceKlineEvent,
    BinanceOpenInterestPayload,
    BinanceSymbolPayload,
    BinanceTradeEvent,
)
from app.market_data.types import (
    NormalizedFundingRate,
    NormalizedOhlcvBar,
    NormalizedOpenInterest,
    NormalizedOrderBookLevel,
    NormalizedOrderBookSnapshot,
    NormalizedSymbolMetadata,
    NormalizedTrade,
)


def utc_datetime_from_ms(value: int | float | str | None) -> datetime | None:
    if value in (None, ""):
        return None
    return datetime.fromtimestamp(int(value) / 1000, tz=timezone.utc)


def decimal_from_value(value: Any) -> Decimal:
    return Decimal(str(value))


def extract_filter_value(filters: Sequence[Any], filter_type: str, field_name: str) -> Decimal | None:
    for filter_payload in filters:
        payload = filter_payload.model_dump() if hasattr(filter_payload, "model_dump") else dict(filter_payload)
        if payload.get("filter_type") == filter_type or payload.get("filterType") == filter_type:
            raw_value = payload.get(field_name) or payload.get(field_name[0].lower() + field_name[1:])
            if raw_value not in (None, ""):
                return decimal_from_value(raw_value)
    return None


def normalize_symbol_metadata(exchange_code: str, payload: BinanceSymbolPayload | Mapping[str, Any]) -> NormalizedSymbolMetadata:
    parsed = payload if isinstance(payload, BinanceSymbolPayload) else BinanceSymbolPayload.model_validate(payload)
    return NormalizedSymbolMetadata(
        exchange_code=exchange_code,
        symbol=parsed.symbol.upper(),
        base_asset=parsed.base_asset.upper(),
        quote_asset=parsed.quote_asset.upper(),
        status=parsed.status.upper(),
        contract_type=parsed.contract_type.upper() if parsed.contract_type else None,
        price_precision=parsed.price_precision,
        quantity_precision=parsed.quantity_precision,
        tick_size=extract_filter_value(parsed.filters, "PRICE_FILTER", "tick_size"),
        step_size=extract_filter_value(parsed.filters, "LOT_SIZE", "step_size"),
        onboard_at=utc_datetime_from_ms(parsed.onboard_date),
    )


def normalize_rest_kline_row(symbol: str, interval: str, row: Sequence[Any]) -> NormalizedOhlcvBar:
    if len(row) < 11:
        raise ValueError("Binance kline row is shorter than expected")
    return NormalizedOhlcvBar(
        symbol=symbol.upper(),
        interval=interval,
        open_time=utc_datetime_from_ms(row[0]),
        open_price=decimal_from_value(row[1]),
        high_price=decimal_from_value(row[2]),
        low_price=decimal_from_value(row[3]),
        close_price=decimal_from_value(row[4]),
        volume=decimal_from_value(row[5]),
        close_time=utc_datetime_from_ms(row[6]),
        quote_volume=decimal_from_value(row[7]),
        trade_count=int(row[8]),
        taker_buy_base_volume=decimal_from_value(row[9]),
        taker_buy_quote_volume=decimal_from_value(row[10]),
        is_closed=True,
    )


def normalize_trade_event(payload: BinanceTradeEvent | Mapping[str, Any]) -> NormalizedTrade:
    parsed = payload if isinstance(payload, BinanceTradeEvent) else BinanceTradeEvent.model_validate(payload)
    price = decimal_from_value(parsed.price)
    quantity = decimal_from_value(parsed.quantity)
    return NormalizedTrade(
        symbol=parsed.symbol.upper(),
        trade_id=parsed.trade_id,
        event_time=utc_datetime_from_ms(parsed.event_time_ms),
        trade_time=utc_datetime_from_ms(parsed.trade_time_ms),
        price=price,
        quantity=quantity,
        quote_quantity=price * quantity,
        is_buyer_maker=parsed.is_buyer_maker,
    )


def normalize_kline_event(payload: BinanceKlineEvent | Mapping[str, Any]) -> NormalizedOhlcvBar:
    parsed = payload if isinstance(payload, BinanceKlineEvent) else BinanceKlineEvent.model_validate(payload)
    kline = parsed.kline
    return NormalizedOhlcvBar(
        symbol=parsed.symbol.upper(),
        interval=kline.interval,
        open_time=utc_datetime_from_ms(kline.open_time_ms),
        close_time=utc_datetime_from_ms(kline.close_time_ms),
        open_price=decimal_from_value(kline.open_price),
        high_price=decimal_from_value(kline.high_price),
        low_price=decimal_from_value(kline.low_price),
        close_price=decimal_from_value(kline.close_price),
        volume=decimal_from_value(kline.volume),
        quote_volume=decimal_from_value(kline.quote_volume),
        trade_count=kline.trade_count,
        taker_buy_base_volume=decimal_from_value(kline.taker_buy_base_volume),
        taker_buy_quote_volume=decimal_from_value(kline.taker_buy_quote_volume),
        is_closed=kline.is_closed,
        source_event_time=utc_datetime_from_ms(parsed.event_time_ms),
    )


def build_order_book_levels(side: str, levels: Sequence[tuple[str, str]]) -> list[NormalizedOrderBookLevel]:
    normalized: list[NormalizedOrderBookLevel] = []
    for index, level in enumerate(levels):
        price = decimal_from_value(level[0])
        quantity = decimal_from_value(level[1])
        normalized.append(
            NormalizedOrderBookLevel(
                side=side,
                level_index=index,
                price=price,
                quantity=quantity,
                notional=price * quantity,
            )
        )
    return normalized


def normalize_depth_event(payload: BinanceDepthEvent | Mapping[str, Any]) -> NormalizedOrderBookSnapshot:
    parsed = payload if isinstance(payload, BinanceDepthEvent) else BinanceDepthEvent.model_validate(payload)
    bids = build_order_book_levels("bid", parsed.bids)
    asks = build_order_book_levels("ask", parsed.asks)
    return NormalizedOrderBookSnapshot(
        symbol=parsed.symbol.upper(),
        event_time=utc_datetime_from_ms(parsed.event_time_ms),
        transaction_time=utc_datetime_from_ms(parsed.transaction_time_ms),
        first_update_id=parsed.first_update_id,
        final_update_id=parsed.final_update_id,
        previous_final_update_id=parsed.previous_final_update_id,
        bids=bids,
        asks=asks,
        depth_levels=max(len(bids), len(asks), 1),
    )


def normalize_funding_rate_entry(payload: BinanceFundingRatePayload | Mapping[str, Any]) -> NormalizedFundingRate:
    parsed = payload if isinstance(payload, BinanceFundingRatePayload) else BinanceFundingRatePayload.model_validate(payload)
    return NormalizedFundingRate(
        symbol=parsed.symbol.upper(),
        funding_time=utc_datetime_from_ms(parsed.funding_time_ms),
        funding_rate=decimal_from_value(parsed.funding_rate),
        mark_price=decimal_from_value(parsed.mark_price) if parsed.mark_price not in (None, "") else None,
    )


def normalize_open_interest_entry(period: str, payload: BinanceOpenInterestPayload | Mapping[str, Any]) -> NormalizedOpenInterest:
    parsed = payload if isinstance(payload, BinanceOpenInterestPayload) else BinanceOpenInterestPayload.model_validate(payload)
    return NormalizedOpenInterest(
        symbol=parsed.symbol.upper(),
        period=period,
        snapshot_time=utc_datetime_from_ms(parsed.timestamp_ms),
        open_interest=decimal_from_value(parsed.sum_open_interest),
        open_interest_value=decimal_from_value(parsed.sum_open_interest_value) if parsed.sum_open_interest_value not in (None, "") else None,
    )
