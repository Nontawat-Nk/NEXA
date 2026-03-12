from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from app.backtesting.types import HistoricalDataset, HistoricalFrame, HistoricalOpenBar, SimulationParameters
from app.ml.config import load_ml_training_config
from app.ml.dataset import build_training_dataset
from app.ml.feature_schema import ML_FEATURE_NAMES
from app.trading.types import StrategyName, TradingFeatureSnapshot, TradingRegimeState


def make_snapshot(
    *,
    timestamp: datetime,
    close_price: str,
    trend_gap: float = 0.0,
    momentum_20: float = 0.0,
    momentum_5: float = 0.0,
    rsi: float = 50.0,
) -> TradingFeatureSnapshot:
    return TradingFeatureSnapshot(
        instrument_id=1,
        symbol="BTCUSDT",
        interval="1m",
        as_of_time=timestamp,
        feature_version="v1",
        close_price=Decimal(close_price),
        trend_sma_20_gap_bps=trend_gap,
        trend_sma_50_gap_bps=trend_gap,
        trend_ema_21_slope_bps=10.0,
        momentum_return_1_bps=25.0,
        momentum_return_5_bps=momentum_5,
        momentum_return_20_bps=momentum_20,
        momentum_rsi_14=rsi,
        volatility_realized_20=0.02,
        volatility_atr_14_bps=120.0,
        volatility_range_20_bps=180.0,
        micro_spread_bps=2.0,
        micro_orderbook_imbalance_top5=0.1,
        micro_trade_imbalance_50=0.1,
        derivatives_funding_rate=0.0002,
        derivatives_open_interest_change_1_pct=1.0,
        derivatives_open_interest_value=1_000_000.0,
        flow_taker_buy_ratio_20=0.6,
    )


def make_regime(timestamp: datetime) -> TradingRegimeState:
    return TradingRegimeState(
        interval="1m",
        feature_version="v1",
        as_of_time=timestamp,
        regime="trend_up",
        confidence=0.8,
        trend_score=0.75,
        momentum_score=0.7,
        volatility_score=0.4,
        breadth_score=0.6,
        leverage_score=0.55,
        liquidity_score=0.7,
    )


def make_dataset() -> HistoricalDataset:
    t1 = datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc)
    t2 = datetime(2026, 3, 13, 0, 2, tzinfo=timezone.utc)
    t3 = datetime(2026, 3, 13, 0, 3, tzinfo=timezone.utc)
    return HistoricalDataset(
        interval="1m",
        frames=[
            HistoricalFrame(
                timestamp=t1,
                interval="1m",
                snapshots=[make_snapshot(timestamp=t1, close_price="100", trend_gap=120.0, momentum_20=220.0, momentum_5=90.0, rsi=60.0)],
                regime=make_regime(t1),
                open_bars={
                    "BTCUSDT": HistoricalOpenBar(
                        instrument_id=1,
                        symbol="BTCUSDT",
                        interval="1m",
                        open_time=t1,
                        close_time=t2,
                        open_price=Decimal("101"),
                    )
                },
            ),
            HistoricalFrame(
                timestamp=t2,
                interval="1m",
                snapshots=[make_snapshot(timestamp=t2, close_price="103", trend_gap=110.0, momentum_20=180.0, momentum_5=40.0, rsi=58.0)],
                regime=make_regime(t2),
                open_bars={
                    "BTCUSDT": HistoricalOpenBar(
                        instrument_id=1,
                        symbol="BTCUSDT",
                        interval="1m",
                        open_time=t2,
                        close_time=t3,
                        open_price=Decimal("104"),
                    )
                },
            ),
            HistoricalFrame(
                timestamp=t3,
                interval="1m",
                snapshots=[make_snapshot(timestamp=t3, close_price="106", trend_gap=80.0, momentum_20=140.0, momentum_5=20.0, rsi=55.0)],
                regime=make_regime(t3),
                open_bars={},
            ),
        ],
    )


def test_training_dataset_shape_is_stable_and_no_lookahead():
    dataset = build_training_dataset(
        dataset=make_dataset(),
        strategies=[StrategyName.SPOT_TREND_ROTATION],
        label_horizon_bars=1,
        positive_return_threshold_bps=0.0,
        simulation=SimulationParameters(
            initial_capital=Decimal("10000"),
            spot_fee_bps=Decimal("0"),
            spot_slippage_bps=Decimal("0"),
            futures_fee_bps=Decimal("0"),
            futures_slippage_bps=Decimal("0"),
        ),
    )

    assert dataset.feature_names == ML_FEATURE_NAMES
    assert len(dataset.examples) == 2
    first = dataset.examples[0]
    assert first.as_of_time == datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc)
    assert first.entry_time == datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc)
    assert first.exit_time == datetime(2026, 3, 13, 0, 2, tzinfo=timezone.utc)
    assert first.feature_values["signal_confidence"] > 0
    assert first.target_return_bps > 0


def test_sample_ml_config_exists_and_loads():
    sample_path = Path("C:/Users/toxin/Desktop/Programing/coin-base/NEXA/apps/api/config/ml/sample_supervised_overlay.toml")
    config, resolved_path = load_ml_training_config(sample_path)

    assert resolved_path == sample_path
    assert config.run_name == "sample_supervised_overlay"
    assert config.models == ["logistic_regression", "random_forest", "gradient_boosting"]
