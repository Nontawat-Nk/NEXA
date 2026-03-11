from __future__ import annotations

from typing import List

from pydantic import BaseModel


class MarketRegimeResponse(BaseModel):
    ts: str
    regime: str
    confidence: float
    btc_trend_score: float
    alt_strength_score: float
    leverage_heat_score: float
    stablecoin_liquidity_score: float
    onchain_participation_score: float
    reasons: List[str]


class OpportunityItem(BaseModel):
    symbol: str
    setup: str
    score: float
    risk: str
    drivers: List[str]


class RiskItem(BaseModel):
    symbol: str
    setup: str
    score: float
    hazard: str
    drivers: List[str]


class SectorHeatmapItem(BaseModel):
    name: str
    score: float
    rs_vs_btc: float
    delta_24h: float


class ChainHeatmapItem(BaseModel):
    name: str
    score: float
    stablecoin_flow: float
    tvl_delta_7d: float


class ProtocolLeaderItem(BaseModel):
    protocol: str
    chain: str
    sector: str
    metric_value: float
    metric_delta: float
    score: float


class ScatterPoint(BaseModel):
    symbol: str
    funding: float
    open_interest_z: float
    liquidation_proximity: float
    score: float


class LiquidationClusterItem(BaseModel):
    symbol: str
    long_liq_1h: float
    short_liq_1h: float
    proximity: float
    bias: str


class NarrativeHeatItem(BaseModel):
    narrative: str
    intensity: float
    delta_24h: float


class BridgeFlowItem(BaseModel):
    from_chain: str
    to_chain: str
    amount_usd: float
    delta_24h: float


class MarketOverviewResponse(BaseModel):
    regime: "MarketRegimeResponse"
    assets: List["AssetOverviewResponse"]
    opportunities: List[OpportunityItem]
    risks: List[RiskItem]
    sectors: List[SectorHeatmapItem]
    chains: List[ChainHeatmapItem]


class RadarResponse(BaseModel):
    scatter: List[ScatterPoint]
    liquidation_clusters: List[LiquidationClusterItem]
    opportunities: List[OpportunityItem]
    risks: List[RiskItem]


class CapitalFlowResponse(BaseModel):
    chains: List[ChainHeatmapItem]
    sectors: List[SectorHeatmapItem]
    bridge_flows: List[BridgeFlowItem]
    protocol_leaders: List[ProtocolLeaderItem]
    narratives: List[NarrativeHeatItem]


from app.schemas.asset import AssetOverviewResponse

MarketOverviewResponse.model_rebuild()

