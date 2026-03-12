from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from app.backtesting.config import BacktestConfig, build_simulation_parameters, load_backtest_config
from app.backtesting.engine import BacktestEngine
from app.backtesting.reporting import save_backtest_report
from app.backtesting.types import HistoricalDataset, HistoricalFrame, HistoricalOpenBar
from app.backtesting.walk_forward import run_backtest_suite
from app.core.config import Settings
from app.trading.types import StrategyName, TradingFeatureSnapshot, TradingRegimeState


def make_snapshot(
    *,
    timestamp: datetime,
    close_price: str,
    trend_gap: float = 0.0,
    momentum_20: float = 0.0,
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
        momentum_return_20_bps=momentum_20,
        momentum_rsi_14=rsi,
        volatility_atr_14_bps=120.0,
    )


def make_regime(timestamp: datetime) -> TradingRegimeState:
    return TradingRegimeState(
        interval="1m",
        feature_version="v1",
        as_of_time=timestamp,
        regime="trend_up",
        confidence=0.8,
        trend_score=0.7,
        momentum_score=0.7,
        volatility_score=0.4,
        breadth_score=0.6,
        leverage_score=0.5,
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
                snapshots=[make_snapshot(timestamp=t1, close_price="100", trend_gap=100.0, momentum_20=220.0, rsi=60.0)],
                regime=make_regime(t1),
                open_bars={
                    "BTCUSDT": HistoricalOpenBar(
                        instrument_id=1,
                        symbol="BTCUSDT",
                        interval="1m",
                        open_time=t1,
                        close_time=t2,
                        open_price=Decimal("102"),
                    )
                },
            ),
            HistoricalFrame(
                timestamp=t2,
                interval="1m",
                snapshots=[make_snapshot(timestamp=t2, close_price="104", trend_gap=0.0, momentum_20=0.0, rsi=45.0)],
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
                snapshots=[make_snapshot(timestamp=t3, close_price="103", trend_gap=0.0, momentum_20=0.0, rsi=45.0)],
                regime=make_regime(t3),
                open_bars={},
            ),
        ],
    )


def test_backtest_engine_executes_at_next_bar_open_without_lookahead():
    dataset = make_dataset()
    simulation = build_simulation_parameters(
        BacktestConfig(
            run_name="test-run",
            interval="1m",
            symbols=["BTCUSDT"],
            strategies=[StrategyName.SPOT_TREND_ROTATION],
        ),
        Settings(
            paper_initial_capital=Decimal("10000"),
            paper_spot_fee_bps=Decimal("0"),
            paper_spot_slippage_bps=Decimal("0"),
        ),
    )
    engine = BacktestEngine(simulation)

    result = engine.run(
        name="test-run",
        dataset=dataset,
        strategies=[StrategyName.SPOT_TREND_ROTATION],
    )

    assert len(result.executions) == 2
    assert result.executions[0].signal_time == datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc)
    assert result.executions[0].reference_price == Decimal("102")
    assert result.executions[0].reference_price != Decimal("100")
    assert result.trades[0].entry_time == datetime(2026, 3, 13, 0, 1, tzinfo=timezone.utc)
    assert result.trades[0].exit_time == datetime(2026, 3, 13, 0, 3, tzinfo=timezone.utc)


def test_backtest_reports_save_to_predictable_paths(tmp_path):
    dataset = make_dataset()
    config = BacktestConfig(
        run_name="predictable-report",
        interval="1m",
        symbols=["BTCUSDT"],
        strategies=[StrategyName.SPOT_TREND_ROTATION],
        walk_forward={"enabled": True, "train_bars": 1, "test_bars": 1, "step_bars": 1},
        output_root=str(tmp_path),
    )
    simulation = build_simulation_parameters(
        config,
        Settings(
            paper_initial_capital=Decimal("10000"),
            paper_spot_fee_bps=Decimal("0"),
            paper_spot_slippage_bps=Decimal("0"),
        ),
    )

    suite = run_backtest_suite(config=config, dataset=dataset, simulation=simulation)
    output_dir = tmp_path / config.run_name
    save_backtest_report(suite=suite, config=config, output_dir=output_dir)

    assert (output_dir / "manifest.json").exists()
    assert (output_dir / "config.resolved.json").exists()
    assert (output_dir / "portfolio" / "summary.json").exists()
    assert (output_dir / "portfolio" / "equity_curve.svg").exists()
    assert (output_dir / "portfolio" / "drawdown.svg").exists()
    assert (output_dir / "strategies" / "spot_trend_rotation" / "summary.json").exists()
    assert (output_dir / "walk_forward" / "summary.json").exists()
    assert (output_dir / "walk_forward" / "window-001" / "portfolio" / "summary.json").exists()


def test_sample_backtest_config_exists_and_loads():
    sample_path = Path("C:/Users/toxin/Desktop/Programing/coin-base/NEXA/apps/api/config/backtests/sample_btcusdt_walk_forward.toml")
    config, resolved_path = load_backtest_config(sample_path)

    assert resolved_path == sample_path
    assert config.run_name == "sample_btcusdt_walk_forward"
    assert config.strategies == [StrategyName.SPOT_TREND_ROTATION, StrategyName.FUTURES_MOMENTUM_ORDERFLOW]
