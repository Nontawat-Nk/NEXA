from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, AsyncIterator, Sequence

import httpx
import websockets

from app.core.config import Settings
from app.market_data.adapters.base import RawStreamMessage
from app.market_data.binance_schemas import BinanceExchangeInfoPayload, BinanceFundingRatePayload, BinanceOpenInterestPayload, BinanceStreamEnvelope
from app.market_data.normalizers import (
    normalize_funding_rate_entry,
    normalize_open_interest_entry,
    normalize_rest_kline_row,
    normalize_symbol_metadata,
)
from app.market_data.types import NormalizedFundingRate, NormalizedOhlcvBar, NormalizedOpenInterest, NormalizedSymbolMetadata


logger = logging.getLogger(__name__)


class BinanceFuturesAdapter:
    def __init__(self, settings: Settings) -> None:
        self.exchange_code = settings.market_data_exchange_code
        self.exchange_name = settings.market_data_exchange_name
        self._rest_base_url = settings.market_data_rest_base_url.rstrip("/")
        self._ws_base_url = settings.market_data_ws_base_url.rstrip("/")
        self._timeout = settings.market_data_http_timeout_seconds
        self._ping_interval = settings.market_data_ws_ping_interval_seconds
        self._ping_timeout = settings.market_data_ws_ping_timeout_seconds
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "BinanceFuturesAdapter":
        await self.open()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.close()

    async def open(self) -> None:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self._rest_base_url, timeout=self._timeout)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def fetch_symbol_metadata(self, symbols: Sequence[str] | None = None) -> list[NormalizedSymbolMetadata]:
        payload = await self._get_json("/fapi/v1/exchangeInfo")
        exchange_info = BinanceExchangeInfoPayload.model_validate(payload)
        requested = {symbol.upper() for symbol in symbols} if symbols else None
        entries = [
            normalize_symbol_metadata(self.exchange_code, symbol_payload)
            for symbol_payload in exchange_info.symbols
            if requested is None or symbol_payload.symbol.upper() in requested
        ]
        return entries

    async def fetch_historical_ohlcv(
        self,
        symbol: str,
        interval: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 1000,
    ) -> list[NormalizedOhlcvBar]:
        params: dict[str, Any] = {
            "symbol": symbol.upper(),
            "interval": interval,
            "limit": limit,
        }
        if start_time is not None:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time is not None:
            params["endTime"] = int(end_time.timestamp() * 1000)
        payload = await self._get_json("/fapi/v1/klines", params=params)
        return [normalize_rest_kline_row(symbol, interval, row) for row in payload]

    async def fetch_funding_rates(
        self,
        symbol: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[NormalizedFundingRate]:
        params: dict[str, Any] = {
            "symbol": symbol.upper(),
            "limit": limit,
        }
        if start_time is not None:
            params["startTime"] = int(start_time.timestamp() * 1000)
        if end_time is not None:
            params["endTime"] = int(end_time.timestamp() * 1000)
        payload = await self._get_json("/fapi/v1/fundingRate", params=params)
        return [normalize_funding_rate_entry(BinanceFundingRatePayload.model_validate(item)) for item in payload]

    async def fetch_open_interest(
        self,
        symbol: str,
        *,
        period: str,
        limit: int = 100,
    ) -> list[NormalizedOpenInterest]:
        payload = await self._get_json(
            "/futures/data/openInterestHist",
            params={
                "symbol": symbol.upper(),
                "period": period,
                "limit": limit,
            },
        )
        return [
            normalize_open_interest_entry(period, BinanceOpenInterestPayload.model_validate(item))
            for item in payload
        ]

    def build_combined_stream_url(
        self,
        *,
        symbols: Sequence[str],
        intervals: Sequence[str],
        depth_levels: int,
        depth_speed_ms: int,
    ) -> str:
        stream_names: list[str] = []
        for symbol in symbols:
            stream_symbol = symbol.lower()
            stream_names.append(f"{stream_symbol}@trade")
            stream_names.append(f"{stream_symbol}@depth{depth_levels}@{depth_speed_ms}ms")
            for interval in intervals:
                stream_names.append(f"{stream_symbol}@kline_{interval}")
        joined = "/".join(stream_names)
        return f"{self._ws_base_url}/stream?streams={joined}"

    async def stream_market_data(
        self,
        *,
        symbols: Sequence[str],
        intervals: Sequence[str],
        depth_levels: int,
        depth_speed_ms: int,
    ) -> AsyncIterator[RawStreamMessage]:
        url = self.build_combined_stream_url(
            symbols=symbols,
            intervals=intervals,
            depth_levels=depth_levels,
            depth_speed_ms=depth_speed_ms,
        )
        logger.info("opening binance stream: %s", url)
        async with websockets.connect(
            url,
            ping_interval=self._ping_interval,
            ping_timeout=self._ping_timeout,
            max_queue=1000,
        ) as websocket:
            async for message in websocket:
                envelope = BinanceStreamEnvelope.model_validate(json.loads(message))
                yield RawStreamMessage(stream=envelope.stream, data=envelope.data)

    async def _get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        if self._client is None:
            await self.open()
        assert self._client is not None
        response = await self._client.get(path, params=params)
        response.raise_for_status()
        return response.json()
