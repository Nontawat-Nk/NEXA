from __future__ import annotations

from decimal import Decimal

from app.features.definitions import FEATURE_DEFINITIONS
from app.trading.types import StrategySignalPayload, TradingFeatureSnapshot, TradingRegimeState


REGIME_VALUES = [
    "range",
    "trend_up",
    "overheated_uptrend",
    "trend_down",
    "high_vol_range",
    "other",
]

STRATEGY_FEATURE_NAMES = [
    "strategy_spot_trend_rotation",
    "strategy_futures_momentum_orderflow",
]
MARKET_TYPE_FEATURE_NAMES = [
    "market_type_spot",
    "market_type_futures",
]
DIRECTION_FEATURE_NAMES = [
    "direction_long",
    "direction_short",
]
REGIME_FEATURE_NAMES = [f"regime_{value}" for value in REGIME_VALUES]
SIGNAL_FEATURE_NAMES = [
    "signal_confidence",
    "signal_rr",
    "signal_notional_fraction",
    "signal_max_position_fraction",
    "signal_risk_fraction",
    "signal_stop_distance_bps",
    "signal_target_one_distance_bps",
    "signal_target_two_distance_bps",
    "cross_section_rank",
    "regime_confidence",
    "regime_trend_score",
    "regime_momentum_score",
    "regime_volatility_score",
    "regime_breadth_score",
    "regime_leverage_score",
    "regime_liquidity_score",
]

ML_FEATURE_NAMES = [
    *STRATEGY_FEATURE_NAMES,
    *MARKET_TYPE_FEATURE_NAMES,
    *DIRECTION_FEATURE_NAMES,
    *REGIME_FEATURE_NAMES,
    *SIGNAL_FEATURE_NAMES,
    *[definition.name for definition in FEATURE_DEFINITIONS],
]


def _bps_distance(reference: Decimal, comparison: Decimal) -> float:
    if reference <= 0:
        return 0.0
    return float(((comparison / reference) - Decimal("1")) * Decimal("10000"))


def build_ml_feature_map(
    *,
    signal: StrategySignalPayload,
    snapshot: TradingFeatureSnapshot,
    regime: TradingRegimeState,
    cross_section_rank: float,
) -> dict[str, float]:
    values = {name: 0.0 for name in ML_FEATURE_NAMES}
    values["strategy_spot_trend_rotation"] = 1.0 if signal.strategy.value == "spot_trend_rotation" else 0.0
    values["strategy_futures_momentum_orderflow"] = 1.0 if signal.strategy.value == "futures_momentum_orderflow" else 0.0
    values["market_type_spot"] = 1.0 if signal.market_type.value == "spot" else 0.0
    values["market_type_futures"] = 1.0 if signal.market_type.value == "futures" else 0.0
    values["direction_long"] = 1.0 if signal.direction.value == "long" else 0.0
    values["direction_short"] = 1.0 if signal.direction.value == "short" else 0.0

    regime_key = regime.regime if regime.regime in REGIME_VALUES else "other"
    values[f"regime_{regime_key}"] = 1.0

    values["signal_confidence"] = float(signal.confidence)
    values["signal_rr"] = float(signal.rr)
    values["signal_notional_fraction"] = float(signal.sizing_hint.notional_fraction)
    values["signal_max_position_fraction"] = float(signal.sizing_hint.max_position_fraction)
    values["signal_risk_fraction"] = float(signal.sizing_hint.risk_fraction)
    values["signal_stop_distance_bps"] = abs(_bps_distance(signal.entry, signal.stop))
    target_prices = [target.price for target in signal.targets]
    if target_prices:
        values["signal_target_one_distance_bps"] = abs(_bps_distance(signal.entry, target_prices[0]))
    if len(target_prices) > 1:
        values["signal_target_two_distance_bps"] = abs(_bps_distance(signal.entry, target_prices[1]))
    values["cross_section_rank"] = cross_section_rank
    values["regime_confidence"] = regime.confidence
    values["regime_trend_score"] = regime.trend_score
    values["regime_momentum_score"] = regime.momentum_score
    values["regime_volatility_score"] = regime.volatility_score
    values["regime_breadth_score"] = regime.breadth_score
    values["regime_leverage_score"] = regime.leverage_score
    values["regime_liquidity_score"] = regime.liquidity_score

    for definition in FEATURE_DEFINITIONS:
        values[definition.name] = float(getattr(snapshot, definition.name, 0.0) or 0.0)

    return values
