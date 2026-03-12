from __future__ import annotations

from app.features.helpers import average, clamp, normalized_score
from app.features.types import ComputedFeatureSnapshot, ComputedRegimeState, RegimeReason


def _feature(snapshot: ComputedFeatureSnapshot, name: str) -> float | None:
    return snapshot.features.get(name)


def _leader_score(snapshot: ComputedFeatureSnapshot) -> float:
    values = [
        _feature(snapshot, "trend_sma_20_gap_bps") or 0.0,
        _feature(snapshot, "momentum_return_5_bps") or 0.0,
        _feature(snapshot, "momentum_return_20_bps") or 0.0,
    ]
    return float(sum(values))


class RegimeClassifier:
    def classify(
        self,
        interval: str,
        snapshots: list[ComputedFeatureSnapshot],
        *,
        feature_version: str,
    ) -> ComputedRegimeState | None:
        if not snapshots:
            return None

        leader = max(snapshots, key=_leader_score)
        btc_snapshot = next((snapshot for snapshot in snapshots if snapshot.symbol == "BTCUSDT"), leader)
        as_of_time = max(snapshot.as_of_time for snapshot in snapshots)

        trend_score = average(
            [
                normalized_score(_feature(btc_snapshot, "trend_sma_20_gap_bps"), -200.0, 200.0),
                normalized_score(_feature(btc_snapshot, "trend_sma_50_gap_bps"), -300.0, 300.0),
                normalized_score(_feature(btc_snapshot, "trend_ema_21_slope_bps"), -50.0, 50.0),
            ]
        )
        momentum_score = average(
            [
                normalized_score(_feature(btc_snapshot, "momentum_return_1_bps"), -120.0, 120.0),
                normalized_score(_feature(btc_snapshot, "momentum_return_5_bps"), -400.0, 400.0),
                normalized_score(_feature(btc_snapshot, "momentum_return_20_bps"), -1_000.0, 1_000.0),
                normalized_score(_feature(btc_snapshot, "momentum_rsi_14"), 30.0, 70.0),
            ]
        )
        volatility_score = average(
            [
                normalized_score(_feature(btc_snapshot, "volatility_realized_20"), 0.002, 0.08),
                normalized_score(_feature(btc_snapshot, "volatility_atr_14_bps"), 20.0, 600.0),
                normalized_score(_feature(btc_snapshot, "volatility_range_20_bps"), 40.0, 1_200.0),
            ]
        )
        breadth_score = average(
            [
                1.0 if (_feature(snapshot, "trend_sma_20_gap_bps") or 0.0) > 0.0 else 0.0
                for snapshot in snapshots
            ]
        )
        leverage_score = average(
            [
                normalized_score(_feature(btc_snapshot, "derivatives_funding_rate"), -0.0005, 0.0015),
                normalized_score(_feature(btc_snapshot, "derivatives_open_interest_change_1_pct"), -4.0, 4.0),
            ]
        )
        liquidity_score = average(
            [
                1.0 - normalized_score(abs(_feature(btc_snapshot, "micro_spread_bps") or 0.0), 1.0, 20.0),
                normalized_score(_feature(btc_snapshot, "micro_orderbook_imbalance_top5"), -0.30, 0.30),
                normalized_score(_feature(btc_snapshot, "micro_trade_imbalance_50"), -0.30, 0.30),
            ]
        )
        liquidity_score = clamp(liquidity_score, 0.0, 1.0)

        regime = "range"
        if trend_score >= 0.70 and momentum_score >= 0.60 and breadth_score >= 0.55:
            regime = "trend_up"
        if trend_score >= 0.70 and momentum_score >= 0.60 and leverage_score >= 0.75:
            regime = "overheated_uptrend"
        if trend_score <= 0.35 and momentum_score <= 0.40 and breadth_score <= 0.45:
            regime = "trend_down"
        if 0.40 <= trend_score <= 0.60 and volatility_score >= 0.70:
            regime = "high_vol_range"

        confidence = clamp(
            average(
                [
                    abs(trend_score - 0.5) * 2.0,
                    abs(momentum_score - 0.5) * 2.0,
                    abs(breadth_score - 0.5) * 2.0,
                    max(volatility_score, leverage_score),
                ]
            ),
            0.0,
            1.0,
        )

        reasons = [
            RegimeReason(
                key="trend_score",
                value=trend_score,
                threshold=0.70 if regime in {"trend_up", "overheated_uptrend"} else 0.35,
                comparison=">=" if regime in {"trend_up", "overheated_uptrend"} else "<=",
                message=f"BTC trend score is {trend_score:.3f}.",
            ),
            RegimeReason(
                key="breadth_score",
                value=breadth_score,
                threshold=0.55 if regime in {"trend_up", "overheated_uptrend"} else 0.45,
                comparison=">=" if regime in {"trend_up", "overheated_uptrend"} else "<=",
                message=f"Cross-sectional breadth is {breadth_score:.3f} across {len(snapshots)} instruments.",
            ),
            RegimeReason(
                key="leverage_score" if regime == "overheated_uptrend" else "volatility_score",
                value=leverage_score if regime == "overheated_uptrend" else volatility_score,
                threshold=0.75 if regime == "overheated_uptrend" else 0.70,
                comparison=">=",
                message=(
                    f"Leverage score is {leverage_score:.3f}, indicating crowded upside."
                    if regime == "overheated_uptrend"
                    else f"Volatility score is {volatility_score:.3f}."
                ),
            ),
        ]

        return ComputedRegimeState(
            interval=interval,
            feature_version=feature_version,
            as_of_time=as_of_time,
            regime=regime,
            confidence=confidence,
            trend_score=trend_score,
            momentum_score=momentum_score,
            volatility_score=volatility_score,
            breadth_score=breadth_score,
            leverage_score=leverage_score,
            liquidity_score=liquidity_score,
            instrument_count=len(snapshots),
            leader_symbol=leader.symbol,
            reason_bundle=reasons,
        )
