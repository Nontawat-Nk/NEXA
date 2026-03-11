from __future__ import annotations

from typing import List

from app.services.adapters.interfaces import (
    AssetDescriptor,
    BinanceAdapter,
    BridgeFlow,
    ChainMetric,
    CoinGeckoAdapter,
    CoinGlassAdapter,
    DefiLlamaAdapter,
    DerivativesSnapshot,
    DuneAdapter,
    FlowSnapshot,
    GlassnodeAdapter,
    NarrativeHeat,
    OhlcvPoint,
    OrderbookSnapshot,
    ProtocolMetric,
    SectorMetric,
    TickerSnapshot,
)


class _NotImplementedLiveMixin:
    def _raise(self) -> None:
        raise NotImplementedError(
            "Live provider is not implemented yet. Keep DATA_PROVIDER_MODE=mock until API clients are added."
        )


class LiveBinanceAdapter(_NotImplementedLiveMixin, BinanceAdapter):
    def get_assets(self) -> List[AssetDescriptor]:
        self._raise()

    def get_tickers(self) -> List[TickerSnapshot]:
        self._raise()

    def get_ohlcv(self, symbol: str, timeframe: str, venue: str) -> List[OhlcvPoint]:
        self._raise()

    def get_orderbook(self, symbol: str) -> OrderbookSnapshot:
        self._raise()


class LiveCoinGlassAdapter(_NotImplementedLiveMixin, CoinGlassAdapter):
    def get_derivatives(self, symbol: str) -> DerivativesSnapshot:
        self._raise()


class LiveCoinGeckoAdapter(_NotImplementedLiveMixin, CoinGeckoAdapter):
    def get_market_caps(self) -> List[TickerSnapshot]:
        self._raise()

    def get_sector_metrics(self) -> List[SectorMetric]:
        self._raise()


class LiveDefiLlamaAdapter(_NotImplementedLiveMixin, DefiLlamaAdapter):
    def get_chain_metrics(self) -> List[ChainMetric]:
        self._raise()

    def get_protocol_leaders(self, metric: str, period: str) -> List[ProtocolMetric]:
        self._raise()


class LiveDuneAdapter(_NotImplementedLiveMixin, DuneAdapter):
    def get_bridge_flows(self) -> List[BridgeFlow]:
        self._raise()

    def get_narrative_heat(self) -> List[NarrativeHeat]:
        self._raise()


class LiveGlassnodeAdapter(_NotImplementedLiveMixin, GlassnodeAdapter):
    def get_flows(self, symbol: str) -> FlowSnapshot:
        self._raise()

