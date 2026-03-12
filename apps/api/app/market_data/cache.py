from __future__ import annotations

import json
import logging
from inspect import isawaitable
from datetime import datetime
from decimal import Decimal
from typing import Any

from redis.asyncio import Redis

from app.market_data.types import (
    NormalizedFundingRate,
    NormalizedOhlcvBar,
    NormalizedOpenInterest,
    NormalizedOrderBookSnapshot,
    NormalizedTrade,
)


logger = logging.getLogger(__name__)


def _serialize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}
    return value


class LatestSnapshotCache:
    def __init__(self, redis_url: str, ttl_seconds: int) -> None:
        self._redis_url = redis_url
        self._ttl_seconds = ttl_seconds
        self._redis: Redis | None = None

    async def connect(self) -> None:
        if self._redis is None:
            self._redis = Redis.from_url(self._redis_url, decode_responses=True)

    async def close(self) -> None:
        if self._redis is not None:
            close_method = getattr(self._redis, "aclose", None)
            result = close_method() if close_method is not None else self._redis.close()
            if isawaitable(result):
                await result
            self._redis = None

    async def set_latest_trade(self, exchange_code: str, payload: NormalizedTrade) -> None:
        await self._set_snapshot(exchange_code, payload.symbol, "trade", payload.model_dump())

    async def set_latest_kline(self, exchange_code: str, payload: NormalizedOhlcvBar) -> None:
        cache_key = f"kline:{payload.interval}"
        await self._set_snapshot(exchange_code, payload.symbol, cache_key, payload.model_dump())

    async def set_latest_order_book(self, exchange_code: str, payload: NormalizedOrderBookSnapshot) -> None:
        await self._set_snapshot(exchange_code, payload.symbol, "order_book", payload.model_dump())

    async def set_latest_funding_rate(self, exchange_code: str, payload: NormalizedFundingRate) -> None:
        await self._set_snapshot(exchange_code, payload.symbol, "funding_rate", payload.model_dump())

    async def set_latest_open_interest(self, exchange_code: str, payload: NormalizedOpenInterest) -> None:
        await self._set_snapshot(exchange_code, payload.symbol, "open_interest", payload.model_dump())

    async def _set_snapshot(self, exchange_code: str, symbol: str, channel: str, payload: dict[str, Any]) -> None:
        if self._redis is None:
            return
        cache_key = f"market-data:{exchange_code}:{symbol}:{channel}"
        try:
            serialized = json.dumps(_serialize_value(payload))
            await self._redis.set(cache_key, serialized, ex=self._ttl_seconds)
        except Exception as exc:  # pragma: no cover - network failure path
            logger.warning("redis cache write failed for %s: %s", cache_key, exc)
