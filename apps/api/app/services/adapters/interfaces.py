from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Protocol


@dataclass(frozen=True)
class AssetDescriptor:
    symbol: str
    name: str
    chain: str
    sector: str
    base_price: float
    market_cap: float


@dataclass(frozen=True)
class TickerSnapshot:
    symbol: str
    price: float
    change_24h: float
    volume_24h: float


@dataclass(frozen=True)
class OhlcvPoint:
    ts: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class DerivativesSnapshot:
    symbol: str
    funding_rate: float
    open_interest: float
    open_interest_z: float
    long_short_ratio: float
    long_liq_1h: float
    short_liq_1h: float
    crowding_percentile: float
    liquidation_proximity: float
    taker_imbalance: float


@dataclass(frozen=True)
class OrderbookSnapshot:
    symbol: str
    bid_depth_1pct: float
    ask_depth_1pct: float
    imbalance_1pct: float
    spread_bps: float


@dataclass(frozen=True)
class FlowSnapshot:
    symbol: str
    stablecoin_netflow: float
    exchange_netflow: float
    bridge_inflow: float
    whale_bias: str
    onchain_accumulation: float


@dataclass(frozen=True)
class SectorMetric:
    name: str
    rs_vs_btc: float
    volume_acceleration: float
    tvl_growth: float
    fees_growth: float
    perp_participation: float


@dataclass(frozen=True)
class ChainMetric:
    name: str
    tvl_score: float
    flow_score: float
    volume_score: float
    fees_score: float
    stablecoin_score: float
    stablecoin_flow: float
    tvl_delta_7d: float


@dataclass(frozen=True)
class ProtocolMetric:
    protocol: str
    chain: str
    sector: str
    metric_value: float
    metric_delta: float


@dataclass(frozen=True)
class BridgeFlow:
    from_chain: str
    to_chain: str
    amount_usd: float
    delta_24h: float


@dataclass(frozen=True)
class NarrativeHeat:
    narrative: str
    intensity: float
    delta_24h: float


class BinanceAdapter(Protocol):
    def get_assets(self) -> List[AssetDescriptor]:
        ...

    def get_tickers(self) -> List[TickerSnapshot]:
        ...

    def get_ohlcv(self, symbol: str, timeframe: str, venue: str) -> List[OhlcvPoint]:
        ...

    def get_orderbook(self, symbol: str) -> OrderbookSnapshot:
        ...


class CoinGlassAdapter(Protocol):
    def get_derivatives(self, symbol: str) -> DerivativesSnapshot:
        ...


class CoinGeckoAdapter(Protocol):
    def get_market_caps(self) -> List[TickerSnapshot]:
        ...

    def get_sector_metrics(self) -> List[SectorMetric]:
        ...


class DefiLlamaAdapter(Protocol):
    def get_chain_metrics(self) -> List[ChainMetric]:
        ...

    def get_protocol_leaders(self, metric: str, period: str) -> List[ProtocolMetric]:
        ...


class DuneAdapter(Protocol):
    def get_bridge_flows(self) -> List[BridgeFlow]:
        ...

    def get_narrative_heat(self) -> List[NarrativeHeat]:
        ...


class GlassnodeAdapter(Protocol):
    def get_flows(self, symbol: str) -> FlowSnapshot:
        ...

