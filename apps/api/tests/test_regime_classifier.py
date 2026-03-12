from datetime import datetime, timezone

from app.features.regime import RegimeClassifier
from app.features.types import ComputedFeatureSnapshot


def make_snapshot(symbol: str, **features) -> ComputedFeatureSnapshot:
    baseline = {
        "trend_sma_20_gap_bps": 150.0,
        "trend_sma_50_gap_bps": 200.0,
        "trend_ema_21_slope_bps": 35.0,
        "momentum_return_1_bps": 40.0,
        "momentum_return_5_bps": 180.0,
        "momentum_return_20_bps": 600.0,
        "momentum_rsi_14": 68.0,
        "volatility_realized_20": 0.02,
        "volatility_atr_14_bps": 150.0,
        "volatility_range_20_bps": 500.0,
        "micro_spread_bps": 3.0,
        "micro_orderbook_imbalance_top5": 0.12,
        "micro_trade_imbalance_50": 0.15,
        "derivatives_funding_rate": 0.0003,
        "derivatives_open_interest_change_1_pct": 1.5,
        "derivatives_open_interest_value": 1000000.0,
        "flow_taker_buy_ratio_20": 0.58,
    }
    baseline.update(features)
    return ComputedFeatureSnapshot(
        instrument_id=1,
        symbol=symbol,
        interval="1m",
        feature_version="v1",
        as_of_time=datetime(2026, 3, 12, 1, 0, tzinfo=timezone.utc),
        source_bar_open_time=datetime(2026, 3, 12, 0, 59, tzinfo=timezone.utc),
        source_bar_close_time=datetime(2026, 3, 12, 1, 0, tzinfo=timezone.utc),
        close_price=100.0,
        features=baseline,
        input_bar_count=60,
        input_trade_count=50,
        input_orderbook_levels=10,
    )


def test_regime_classifier_labels_overheated_uptrend():
    classifier = RegimeClassifier()
    btc = make_snapshot("BTCUSDT", derivatives_funding_rate=0.0014, derivatives_open_interest_change_1_pct=3.8)
    eth = make_snapshot("ETHUSDT", trend_sma_20_gap_bps=120.0, momentum_return_5_bps=150.0)

    regime = classifier.classify("1m", [btc, eth], feature_version="v1")

    assert regime is not None
    assert regime.regime == "overheated_uptrend"
    assert regime.leader_symbol == "BTCUSDT"
    assert len(regime.reason_bundle) == 3


def test_regime_classifier_labels_trend_down():
    classifier = RegimeClassifier()
    btc = make_snapshot(
        "BTCUSDT",
        trend_sma_20_gap_bps=-180.0,
        trend_sma_50_gap_bps=-260.0,
        trend_ema_21_slope_bps=-40.0,
        momentum_return_1_bps=-60.0,
        momentum_return_5_bps=-240.0,
        momentum_return_20_bps=-700.0,
        momentum_rsi_14=28.0,
        derivatives_funding_rate=-0.0004,
        derivatives_open_interest_change_1_pct=-2.0,
    )
    eth = make_snapshot("ETHUSDT", trend_sma_20_gap_bps=-80.0, momentum_return_5_bps=-100.0)

    regime = classifier.classify("1m", [btc, eth], feature_version="v1")

    assert regime is not None
    assert regime.regime == "trend_down"
