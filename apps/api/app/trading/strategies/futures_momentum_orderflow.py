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


def generate_futures_momentum_orderflow_signal(
    snapshot: TradingFeatureSnapshot,
    regime: TradingRegimeState,
) -> StrategySignalPayload | None:
    momentum_5 = snapshot.momentum_return_5_bps or 0.0
    micro_trade = snapshot.micro_trade_imbalance_50 or 0.0
    book_imbalance = snapshot.micro_orderbook_imbalance_top5 or 0.0
    open_interest_change = snapshot.derivatives_open_interest_change_1_pct or 0.0
    funding = snapshot.derivatives_funding_rate or 0.0
    atr_bps = snapshot.volatility_atr_14_bps or 180.0

    long_setup = momentum_5 >= 80.0 and micro_trade >= 0.05 and book_imbalance >= 0.04 and open_interest_change >= 0.5
    short_setup = momentum_5 <= -80.0 and micro_trade <= -0.05 and book_imbalance <= -0.04 and open_interest_change <= -0.5

    if not long_setup and not short_setup:
        return None

    direction = SignalDirection.LONG if long_setup else SignalDirection.SHORT
    confidence_value = clamp(
        (
            (min(abs(momentum_5), 400.0) / 400.0) * 0.30
            + (min(abs(micro_trade), 0.40) / 0.40) * 0.25
            + (min(abs(book_imbalance), 0.40) / 0.40) * 0.20
            + (min(abs(open_interest_change), 4.0) / 4.0) * 0.15
            + (min(abs(funding), 0.0015) / 0.0015) * 0.10
        ),
        0.0,
        1.0,
    )
    confidence = score_to_decimal(confidence_value)
    entry = snapshot.close_price
    stop_buffer_bps = Decimal(str(max(atr_bps * 0.9, 100.0))) / Decimal("10000")
    if direction is SignalDirection.LONG:
        stop = (entry * (Decimal("1") - stop_buffer_bps)).quantize(Decimal("0.00000001"))
    else:
        stop = (entry * (Decimal("1") + stop_buffer_bps)).quantize(Decimal("0.00000001"))
    risk = abs(entry - stop)
    if direction is SignalDirection.LONG:
        target_one = (entry + (risk * Decimal("1.8"))).quantize(Decimal("0.00000001"))
        target_two = (entry + (risk * Decimal("3.0"))).quantize(Decimal("0.00000001"))
    else:
        target_one = (entry - (risk * Decimal("1.8"))).quantize(Decimal("0.00000001"))
        target_two = (entry - (risk * Decimal("3.0"))).quantize(Decimal("0.00000001"))

    rr = risk_reward(entry, stop, target_two)
    reasons = [
        SignalReason(
            code="momentum_impulse",
            message=f"5-bar momentum is {momentum_5:.2f} bps.",
            metric="momentum_return_5_bps",
            value=momentum_5,
            threshold=80.0 if direction is SignalDirection.LONG else -80.0,
            comparison=">=" if direction is SignalDirection.LONG else "<=",
        ),
        SignalReason(
            code="trade_imbalance",
            message=f"Trade imbalance is {micro_trade:.3f} and order book imbalance is {book_imbalance:.3f}.",
            metric="micro_trade_imbalance_50",
            value=micro_trade,
            threshold=0.05 if direction is SignalDirection.LONG else -0.05,
            comparison=">=" if direction is SignalDirection.LONG else "<=",
        ),
        SignalReason(
            code="derivatives_confirmation",
            message=f"Open interest change is {open_interest_change:.2f}% with funding {funding:.6f}.",
            metric="derivatives_open_interest_change_1_pct",
            value=open_interest_change,
            threshold=0.5 if direction is SignalDirection.LONG else -0.5,
            comparison=">=" if direction is SignalDirection.LONG else "<=",
        ),
    ]
    sizing_hint = SizingHint(
        notional_fraction=(Decimal("0.03") + (confidence * Decimal("0.06"))).quantize(Decimal("0.00000001")),
        max_position_fraction=Decimal("0.12"),
        risk_fraction=(Decimal("0.004") + (confidence * Decimal("0.006"))).quantize(Decimal("0.00000001")),
    )
    return StrategySignalPayload(
        strategy=StrategyName.FUTURES_MOMENTUM_ORDERFLOW,
        market_type=MarketType.FUTURES,
        symbol=snapshot.symbol,
        interval=snapshot.interval,
        as_of_time=snapshot.as_of_time,
        direction=direction,
        confidence=confidence,
        regime=regime.regime,
        reasons=reasons,
        entry=entry,
        stop=stop,
        targets=[
            SignalTarget(label="t1", price=target_one),
            SignalTarget(label="t2", price=target_two),
        ],
        rr=rr,
        sizing_hint=sizing_hint,
        signal_version=SIGNAL_VERSION,
    )
