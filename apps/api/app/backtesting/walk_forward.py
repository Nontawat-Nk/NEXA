from __future__ import annotations

from dataclasses import dataclass

from app.backtesting.config import BacktestConfig
from app.backtesting.engine import BacktestEngine
from app.backtesting.types import BacktestSuiteResult, HistoricalDataset, SimulationParameters, WalkForwardWindowResult
from app.trading.types import StrategyName


@dataclass(frozen=True)
class WalkForwardWindow:
    window_id: str
    train_start_index: int | None
    train_end_index: int | None
    test_start_index: int
    test_end_index: int


def build_walk_forward_windows(dataset: HistoricalDataset, config: BacktestConfig) -> list[WalkForwardWindow]:
    walk_forward = config.walk_forward
    if not walk_forward.enabled:
        return []
    timestamps = dataset.timestamps
    if len(timestamps) < walk_forward.test_bars:
        return []

    windows: list[WalkForwardWindow] = []
    step = walk_forward.step_bars or walk_forward.test_bars
    test_start_index = walk_forward.train_bars
    window_number = 1

    while test_start_index + walk_forward.test_bars <= len(timestamps):
        windows.append(
            WalkForwardWindow(
                window_id=f"window-{window_number:03d}",
                train_start_index=max(0, test_start_index - walk_forward.train_bars) if walk_forward.train_bars > 0 else None,
                train_end_index=(test_start_index - 1) if walk_forward.train_bars > 0 and test_start_index > 0 else None,
                test_start_index=test_start_index,
                test_end_index=test_start_index + walk_forward.test_bars,
            )
        )
        window_number += 1
        test_start_index += step
    return windows


def run_backtest_suite(
    *,
    config: BacktestConfig,
    dataset: HistoricalDataset,
    simulation: SimulationParameters,
) -> BacktestSuiteResult:
    engine = BacktestEngine(simulation)
    portfolio_result = engine.run(name=f"{config.run_name}-portfolio", dataset=dataset, strategies=config.strategies)
    strategy_results = {
        strategy.value: engine.run(
            name=f"{config.run_name}-{strategy.value}",
            dataset=dataset,
            strategies=[strategy],
        )
        for strategy in config.strategies
    }

    walk_forward_results: list[WalkForwardWindowResult] = []
    for window in build_walk_forward_windows(dataset, config):
        test_dataset = dataset.slice_by_index(window.test_start_index, window.test_end_index)
        window_portfolio = engine.run(
            name=f"{config.run_name}-{window.window_id}-portfolio",
            dataset=test_dataset,
            strategies=config.strategies,
        )
        window_strategies = {
            strategy.value: engine.run(
                name=f"{config.run_name}-{window.window_id}-{strategy.value}",
                dataset=test_dataset,
                strategies=[strategy],
            )
            for strategy in config.strategies
        }
        walk_forward_results.append(
            WalkForwardWindowResult(
                window_id=window.window_id,
                train_start=dataset.frames[window.train_start_index].timestamp if window.train_start_index is not None and dataset.frames else None,
                train_end=dataset.frames[window.train_end_index].timestamp if window.train_end_index is not None and dataset.frames else None,
                test_start=dataset.frames[window.test_start_index].timestamp,
                test_end=dataset.frames[window.test_end_index - 1].timestamp,
                portfolio=window_portfolio,
                strategies=window_strategies,
            )
        )

    return BacktestSuiteResult(
        run_name=config.run_name,
        portfolio=portfolio_result,
        strategies=strategy_results,
        walk_forward=walk_forward_results,
    )
