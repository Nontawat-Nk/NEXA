from __future__ import annotations

from decimal import Decimal

from app.trading.constants import SIGNAL_VERSION
from app.trading.helpers import clamp, risk_reward, score_to_decimal
from app.trading.types import (
    MarketType,
    SignalDirection,
    SignalReason,
    SignalTarget,
    SizingHint,
    StrategyName,
    StrategySignalPayload,
    TradingFeatureSnapshot,
    TradingRegimeState,
)


def generate_spot_trend_rotation_signal(
    snapshot: TradingFeatureSnapshot,
    regime: TradingRegimeState,
    *,
    cross_section_rank: float,
) -> StrategySignalPayload | None:
    if regime.regime not in {"trend_up", "overheated_uptrend", "range"}:
        return None

    trend_gap = snapshot.trend_sma_20_gap_bps or 0.0
    momentum_20 = snapshot.momentum_return_20_bps or 0.0
    rsi = snapshot.momentum_rsi_14 or 0.0
    atr_bps = snapshot.volatility_atr_14_bps or 150.0

    if trend_gap < 40.0 or momentum_20 < 120.0 or rsi < 52.0 or cross_section_rank < 0.60:
        return None

    confidence_value = clamp(
        (
            (min(trend_gap, 220.0) / 220.0) * 0.30
            + (min(momentum_20, 800.0) / 800.0) * 0.30
            + (min(max(rsi - 50.0, 0.0), 25.0) / 25.0) * 0.20
            + cross_section_rank * 0.20
        ),
        0.0,
        1.0,
    )
    confidence = score_to_decimal(confidence_value)
    entry = snapshot.close_price
    stop_buffer_bps = Decimal(str(max(atr_bps * 1.15, 120.0))) / Decimal("10000")
    stop = (entry * (Decimal("1") - stop_buffer_bps)).quantize(Decimal("0.00000001"))
    risk = entry - stop
    target_one = (entry + (risk * Decimal("1.5"))).quantize(Decimal("0.00000001"))
    target_two = (entry + (risk * Decimal("2.5"))).quantize(Decimal("0.00000001"))
    rr = risk_reward(entry, stop, target_two)
    sizing_hint = SizingHint(
        notional_fraction=(Decimal("0.04") + (confidence * Decimal("0.08"))).quantize(Decimal("0.00000001")),
        max_position_fraction=Decimal("0.18"),
        risk_fraction=(Decimal("0.005") + (confidence * Decimal("0.005"))).quantize(Decimal("0.00000001")),
    )
    reasons = [
        SignalReason(
            code="trend_strength",
            message=f"20-bar trend gap is {trend_gap:.2f} bps.",
            metric="trend_sma_20_gap_bps",
            value=trend_gap,
            threshold=40.0,
            comparison=">=",
        ),
        SignalReason(
            code="rotation_rank",
            message=f"Cross-sectional rank is {cross_section_rank:.2%}.",
            metric="cross_section_rank",
            value=cross_section_rank,
            threshold=0.60,
            comparison=">=",
        ),
        SignalReason(
            code="momentum_confirmation",
            message=f"20-bar momentum is {momentum_20:.2f} bps with RSI {rsi:.2f}.",
            metric="momentum_return_20_bps",
            value=momentum_20,
            threshold=120.0,
            comparison=">=",
        ),
    ]
    targets = [
        SignalTarget(label="t1", price=target_one),
        SignalTarget(label="t2", price=target_two),
    ]
    return StrategySignalPayload(
        strategy=StrategyName.SPOT_TREND_ROTATION,
        market_type=MarketType.SPOT,
        symbol=snapshot.symbol,
        interval=snapshot.interval,
        as_of_time=snapshot.as_of_time,
        direction=SignalDirection.LONG,
        confidence=confidence,
        regime=regime.regime,
        reasons=reasons,
        entry=entry,
        stop=stop,
        targets=targets,
        rr=rr,
        sizing_hint=sizing_hint,
        signal_version=SIGNAL_VERSION,
    )
