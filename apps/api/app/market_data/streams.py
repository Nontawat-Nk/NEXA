from __future__ import annotations

from typing import TypeAlias

from app.market_data.adapters.base import RawStreamMessage
from app.market_data.normalizers import normalize_depth_event, normalize_kline_event, normalize_trade_event
from app.market_data.types import NormalizedOhlcvBar, NormalizedOrderBookSnapshot, NormalizedTrade, StreamKind


NormalizedStreamPayload: TypeAlias = NormalizedTrade | NormalizedOhlcvBar | NormalizedOrderBookSnapshot


def parse_stream_message(message: RawStreamMessage) -> tuple[StreamKind, NormalizedStreamPayload]:
    event_type = message.data.get("e")
    if event_type == "trade":
        return StreamKind.TRADE, normalize_trade_event(message.data)
    if event_type == "kline":
        return StreamKind.KLINE, normalize_kline_event(message.data)
    if event_type == "depthUpdate":
        return StreamKind.ORDER_BOOK, normalize_depth_event(message.data)
    raise ValueError(f"unsupported stream payload type: {event_type!r}")
