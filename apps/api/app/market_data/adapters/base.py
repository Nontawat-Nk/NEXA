from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, AsyncIterator, Protocol, Sequence

from app.market_data.types import NormalizedFundingRate, NormalizedOhlcvBar, NormalizedOpenInterest, NormalizedSymbolMetadata


@dataclass(frozen=True)
class RawStreamMessage:
    stream: str
    data: dict[str, Any]


class ExchangeAdapter(Protocol):
    exchange_code: str
    exchange_name: str

    async def fetch_symbol_metadata(self, symbols: Sequence[str] | None = None) -> list[NormalizedSymbolMetadata]: ...

    async def fetch_historical_ohlcv(
        self,
        symbol: str,
        interval: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 1000,
    ) -> list[NormalizedOhlcvBar]: ...

    async def fetch_funding_rates(
        self,
        symbol: str,
        *,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 100,
    ) -> list[NormalizedFundingRate]: ...

    async def fetch_open_interest(
        self,
        symbol: str,
        *,
        period: str,
        limit: int = 100,
    ) -> list[NormalizedOpenInterest]: ...

    async def stream_market_data(
        self,
        *,
        symbols: Sequence[str],
        intervals: Sequence[str],
        depth_levels: int,
        depth_speed_ms: int,
    ) -> AsyncIterator[RawStreamMessage]: ...
