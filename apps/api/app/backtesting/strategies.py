from __future__ import annotations

from collections.abc import Sequence

from app.trading.strategies import generate_futures_momentum_orderflow_signal, generate_spot_trend_rotation_signal
from app.trading.types import StrategyName, StrategySignalPayload, TradingFeatureSnapshot, TradingRegimeState


def rank_snapshots(snapshots: Sequence[TradingFeatureSnapshot]) -> dict[str, float]:
    scored = sorted(
        snapshots,
        key=lambda snapshot: (
            snapshot.trend_sma_20_gap_bps or 0.0,
            snapshot.momentum_return_20_bps or 0.0,
            snapshot.momentum_return_5_bps or 0.0,
        ),
        reverse=True,
    )
    if not scored:
        return {}
    denominator = max(len(scored) - 1, 1)
    return {snapshot.symbol: 1.0 - (index / denominator) for index, snapshot in enumerate(scored)}


def generate_signal(
    strategy: StrategyName,
    snapshot: TradingFeatureSnapshot,
    regime: TradingRegimeState,
    *,
    cross_section_rank: float,
) -> StrategySignalPayload | None:
    if strategy is StrategyName.SPOT_TREND_ROTATION:
        return generate_spot_trend_rotation_signal(snapshot, regime, cross_section_rank=cross_section_rank)
    if strategy is StrategyName.FUTURES_MOMENTUM_ORDERFLOW:
        return generate_futures_momentum_orderflow_signal(snapshot, regime)
    raise ValueError(f"unsupported strategy: {strategy}")
