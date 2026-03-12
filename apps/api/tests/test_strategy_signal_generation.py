from datetime import datetime, timezone
from decimal import Decimal

from app.trading.strategies.futures_momentum_orderflow import generate_futures_momentum_orderflow_signal
from app.trading.strategies.spot_trend_rotation import generate_spot_trend_rotation_signal
from app.trading.types import SignalDirection, TradingFeatureSnapshot, TradingRegimeState


def make_regime(regime: str = "trend_up") -> TradingRegimeState:
    return TradingRegimeState(
        interval="1m",
        feature_version="v1",
        as_of_time=datetime(2026, 3, 13, 0, 0, tzinfo=timezone.utc),
        regime=regime,
        confidence=0.82,
        trend_score=0.78,
        momentum_score=0.74,
        volatility_score=0.32,
        breadth_score=0.66,
        leverage_score=0.58,
        liquidity_score=0.71,
    )


def make_snapshot(**overrides) -> TradingFeatureSnapshot:
    payload = {
        "instrument_id": 1,
        "symbol": "BTCUSDT",
        "interval": "1m",
        "as_of_time": datetime(2026, 3, 13, 0, 0, tzinfo=timezone.utc),
        "feature_version": "v1",
        "close_price": Decimal("100"),
        "trend_sma_20_gap_bps": 120.0,
        "trend_sma_50_gap_bps": 160.0,
        "trend_ema_21_slope_bps": 22.0,
        "momentum_return_1_bps": 45.0,
        "momentum_return_5_bps": 140.0,
        "momentum_return_20_bps": 420.0,
        "momentum_rsi_14": 64.0,
        "volatility_realized_20": 0.022,
        "volatility_atr_14_bps": 130.0,
        "volatility_range_20_bps": 480.0,
        "micro_spread_bps": 3.2,
        "micro_orderbook_imbalance_top5": 0.12,
        "micro_trade_imbalance_50": 0.16,
        "derivatives_funding_rate": 0.0004,
        "derivatives_open_interest_change_1_pct": 1.8,
        "derivatives_open_interest_value": 1250000.0,
        "flow_taker_buy_ratio_20": 0.59,
    }
    payload.update(overrides)
    return TradingFeatureSnapshot(**payload)


def test_spot_trend_rotation_emits_explainable_long_signal():
    signal = generate_spot_trend_rotation_signal(make_snapshot(), make_regime(), cross_section_rank=0.9)

    assert signal is not None
    assert signal.strategy.value == "spot_trend_rotation"
    assert signal.direction is SignalDirection.LONG
    assert signal.regime == "trend_up"
    assert len(signal.reasons) == 3
    assert signal.targets[0].price > signal.entry
    assert signal.stop < signal.entry
    assert signal.rr > Decimal("1")
    assert signal.sizing_hint.notional_fraction > Decimal("0")


def test_futures_momentum_orderflow_emits_explainable_short_signal():
    snapshot = make_snapshot(
        close_price=Decimal("200"),
        momentum_return_5_bps=-180.0,
        micro_orderbook_imbalance_top5=-0.14,
        micro_trade_imbalance_50=-0.18,
        derivatives_open_interest_change_1_pct=-1.6,
        derivatives_funding_rate=-0.0003,
    )
    signal = generate_futures_momentum_orderflow_signal(snapshot, make_regime("trend_down"))

    assert signal is not None
    assert signal.strategy.value == "futures_momentum_orderflow"
    assert signal.direction is SignalDirection.SHORT
    assert signal.targets[0].price < signal.entry
    assert signal.stop > signal.entry
    assert signal.reasons[0].code == "momentum_impulse"
