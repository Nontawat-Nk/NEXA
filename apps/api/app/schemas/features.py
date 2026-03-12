from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class FeatureSnapshotResponse(BaseModel):
    symbol: str
    interval: str
    feature_version: str
    as_of_time: datetime
    source_bar_open_time: datetime
    source_bar_close_time: datetime
    close_price: float
    trend_sma_20_gap_bps: float | None = None
    trend_sma_50_gap_bps: float | None = None
    trend_ema_21_slope_bps: float | None = None
    momentum_return_1_bps: float | None = None
    momentum_return_5_bps: float | None = None
    momentum_return_20_bps: float | None = None
    momentum_rsi_14: float | None = None
    volatility_realized_20: float | None = None
    volatility_atr_14_bps: float | None = None
    volatility_range_20_bps: float | None = None
    micro_spread_bps: float | None = None
    micro_orderbook_imbalance_top5: float | None = None
    micro_trade_imbalance_50: float | None = None
    derivatives_funding_rate: float | None = None
    derivatives_open_interest_change_1_pct: float | None = None
    derivatives_open_interest_value: float | None = None
    flow_taker_buy_ratio_20: float | None = None
    input_bar_count: int
    input_trade_count: int
    input_orderbook_levels: int


class RegimeReasonResponse(BaseModel):
    key: str
    value: float
    threshold: float
    comparison: str
    message: str


class RegimeStateResponse(BaseModel):
    interval: str
    feature_version: str
    as_of_time: datetime
    regime: str
    confidence: float
    trend_score: float
    momentum_score: float
    volatility_score: float
    breadth_score: float
    leverage_score: float
    liquidity_score: float
    instrument_count: int
    leader_symbol: str
    reason_bundle: list[RegimeReasonResponse]
