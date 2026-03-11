from __future__ import annotations

from typing import List

from pydantic import BaseModel


class AssetOverviewResponse(BaseModel):
    symbol: str
    name: str
    price: float
    change_24h: float
    market_cap: float
    funding_rate: float
    open_interest: float
    volume_24h: float
    composite_score: float
    chain: str
    sector: str


class OhlcvPointResponse(BaseModel):
    ts: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class AssetDerivativesResponse(BaseModel):
    open_interest: float
    funding_rate: float
    long_short_ratio: float
    short_liquidations_1h: float
    long_liquidations_1h: float


class AssetFlowsResponse(BaseModel):
    stablecoin_netflow: float
    exchange_netflow: float
    bridge_inflow: float
    whale_bias: str


class AssetSignalResponse(BaseModel):
    symbol: str
    timeframe: str
    squeeze_risk_score: float
    accumulation_score: float
    distribution_score: float
    momentum_score: float
    relative_strength_score: float
    crowding_score: float
    onchain_score: float
    composite_score: float
    reasons: List[str]


class OrderbookResponse(BaseModel):
    bid_depth_1pct: float
    ask_depth_1pct: float
    imbalance_1pct: float
    spread_bps: float


class AssetDetailResponse(BaseModel):
    overview: AssetOverviewResponse
    ohlcv: List[OhlcvPointResponse]
    derivatives: AssetDerivativesResponse
    flows: AssetFlowsResponse
    signal: AssetSignalResponse
    orderbook: OrderbookResponse

