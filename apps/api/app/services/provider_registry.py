from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings
from app.services.adapters.live_providers import (
    LiveBinanceAdapter,
    LiveCoinGeckoAdapter,
    LiveCoinGlassAdapter,
    LiveDefiLlamaAdapter,
    LiveDuneAdapter,
    LiveGlassnodeAdapter,
)
from app.services.adapters.live_support import LiveDataContext
from app.services.adapters.mock_providers import (
    MockBinanceAdapter,
    MockCoinGeckoAdapter,
    MockCoinGlassAdapter,
    MockDefiLlamaAdapter,
    MockDuneAdapter,
    MockGlassnodeAdapter,
)


@dataclass
class ProviderBundle:
    binance: object
    coinglass: object
    coingecko: object
    defillama: object
    dune: object
    glassnode: object


def build_provider_bundle() -> ProviderBundle:
    settings = get_settings()
    if settings.data_provider_mode == "live":
        context = LiveDataContext()
        return ProviderBundle(
            binance=LiveBinanceAdapter(context),
            coinglass=LiveCoinGlassAdapter(context),
            coingecko=LiveCoinGeckoAdapter(context),
            defillama=LiveDefiLlamaAdapter(context),
            dune=LiveDuneAdapter(context),
            glassnode=LiveGlassnodeAdapter(context),
        )

    binance = MockBinanceAdapter()
    tickers = {ticker.symbol: ticker for ticker in binance.get_tickers()}
    return ProviderBundle(
        binance=binance,
        coinglass=MockCoinGlassAdapter(tickers),
        coingecko=MockCoinGeckoAdapter(tickers),
        defillama=MockDefiLlamaAdapter(),
        dune=MockDuneAdapter(),
        glassnode=MockGlassnodeAdapter(),
    )
