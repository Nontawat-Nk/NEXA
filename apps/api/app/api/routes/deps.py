from __future__ import annotations

from functools import lru_cache

from app.services.market_service import MarketIntelService


@lru_cache(maxsize=1)
def get_market_service() -> MarketIntelService:
    return MarketIntelService()

