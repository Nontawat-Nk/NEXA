from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FeatureDefinition:
    name: str
    category: str
    description: str
    unit: str


FEATURE_DEFINITIONS = [
    FeatureDefinition("trend_sma_20_gap_bps", "trend", "Latest close versus the trailing 20-bar simple moving average.", "bps"),
    FeatureDefinition("trend_sma_50_gap_bps", "trend", "Latest close versus the trailing 50-bar simple moving average.", "bps"),
    FeatureDefinition("trend_ema_21_slope_bps", "trend", "One-step slope of the 21-bar exponential moving average.", "bps"),
    FeatureDefinition("momentum_return_1_bps", "momentum", "One-bar close-to-close return.", "bps"),
    FeatureDefinition("momentum_return_5_bps", "momentum", "Five-bar close-to-close return.", "bps"),
    FeatureDefinition("momentum_return_20_bps", "momentum", "Twenty-bar close-to-close return.", "bps"),
    FeatureDefinition("momentum_rsi_14", "momentum", "Fourteen-bar RSI using only trailing closes.", "index"),
    FeatureDefinition("volatility_realized_20", "volatility", "Trailing 20-return realized volatility.", "ratio"),
    FeatureDefinition("volatility_atr_14_bps", "volatility", "Trailing 14-bar average true range scaled by last close.", "bps"),
    FeatureDefinition("volatility_range_20_bps", "volatility", "Trailing 20-bar high-low range scaled by last close.", "bps"),
    FeatureDefinition("micro_spread_bps", "microstructure", "Top-of-book bid/ask spread.", "bps"),
    FeatureDefinition("micro_orderbook_imbalance_top5", "microstructure", "Relative size imbalance across the top five bid/ask levels.", "ratio"),
    FeatureDefinition("micro_trade_imbalance_50", "microstructure", "Aggressor-side quote-volume imbalance across the last 50 trades.", "ratio"),
    FeatureDefinition("derivatives_funding_rate", "derivatives_flow", "Latest funding rate available at or before the feature timestamp.", "ratio"),
    FeatureDefinition("derivatives_open_interest_change_1_pct", "derivatives_flow", "One-step percentage change in open interest.", "pct"),
    FeatureDefinition("derivatives_open_interest_value", "derivatives_flow", "Latest open-interest notional value.", "quote_notional"),
    FeatureDefinition("flow_taker_buy_ratio_20", "derivatives_flow", "Share of taker-buy quote volume across the trailing 20 bars.", "ratio"),
]

FEATURE_NAME_SET = {definition.name for definition in FEATURE_DEFINITIONS}
