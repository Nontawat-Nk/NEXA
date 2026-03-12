from __future__ import annotations

from decimal import Decimal

from app.backtesting.strategies import generate_signal, rank_snapshots
from app.backtesting.types import HistoricalDataset, SimulationParameters
from app.ml.feature_schema import ML_FEATURE_NAMES, build_ml_feature_map
from app.ml.types import DataSplit, MlDataset, MlExample
from app.trading.paper_broker import apply_slippage
from app.trading.types import OrderSide, SignalDirection, StrategyName


def build_training_dataset(
    *,
    dataset: HistoricalDataset,
    strategies: list[StrategyName],
    label_horizon_bars: int,
    positive_return_threshold_bps: float,
    simulation: SimulationParameters,
) -> MlDataset:
    examples: list[MlExample] = []
    if label_horizon_bars <= 0:
        return MlDataset(feature_names=list(ML_FEATURE_NAMES), examples=examples)

    for frame_index, frame in enumerate(dataset.frames[:-label_horizon_bars]):
        if frame.regime is None:
            continue
        exit_frame = dataset.frames[frame_index + label_horizon_bars]
        cross_section_ranks = rank_snapshots(frame.snapshots)
        exit_snapshots = {snapshot.symbol: snapshot for snapshot in exit_frame.snapshots}

        for snapshot in frame.snapshots:
            entry_bar = frame.open_bars.get(snapshot.symbol)
            exit_snapshot = exit_snapshots.get(snapshot.symbol)
            if entry_bar is None or exit_snapshot is None:
                continue
            cross_section_rank = cross_section_ranks.get(snapshot.symbol, 0.0)
            for strategy in strategies:
                signal = generate_signal(
                    strategy,
                    snapshot,
                    frame.regime,
                    cross_section_rank=cross_section_rank,
                )
                if signal is None:
                    continue
                target_return_bps = compute_target_return_bps(
                    direction=signal.direction,
                    market_type=signal.market_type.value,
                    entry_price=entry_bar.open_price,
                    exit_price=exit_snapshot.close_price,
                    simulation=simulation,
                )
                examples.append(
                    MlExample(
                        strategy=signal.strategy,
                        symbol=signal.symbol,
                        market_type=signal.market_type,
                        interval=signal.interval,
                        regime=signal.regime,
                        direction=signal.direction,
                        as_of_time=signal.as_of_time,
                        entry_time=entry_bar.open_time,
                        exit_time=exit_snapshot.as_of_time,
                        feature_version=snapshot.feature_version,
                        signal_version=signal.signal_version,
                        target_label=1 if target_return_bps >= positive_return_threshold_bps else 0,
                        target_return_bps=target_return_bps,
                        feature_values=build_ml_feature_map(
                            signal=signal,
                            snapshot=snapshot,
                            regime=frame.regime,
                            cross_section_rank=cross_section_rank,
                        ),
                    )
                )
    return MlDataset(feature_names=list(ML_FEATURE_NAMES), examples=examples)


def split_dataset(dataset: MlDataset, *, train_fraction: float, validation_fraction: float, test_fraction: float) -> DataSplit:
    total = len(dataset.examples)
    train_end = int(total * train_fraction)
    validation_end = train_end + int(total * validation_fraction)
    if total > 0 and validation_end >= total:
        validation_end = max(train_end, total - 1)
    return DataSplit(
        train=dataset.slice(0, train_end),
        validation=dataset.slice(train_end, validation_end),
        test=dataset.slice(validation_end, total),
    )


def compute_target_return_bps(
    *,
    direction: SignalDirection,
    market_type: str,
    entry_price: Decimal,
    exit_price: Decimal,
    simulation: SimulationParameters,
) -> float:
    if entry_price <= 0:
        return 0.0
    if market_type == "spot":
        fee_bps = simulation.spot_fee_bps
        slippage_bps = simulation.spot_slippage_bps
    else:
        fee_bps = simulation.futures_fee_bps
        slippage_bps = simulation.futures_slippage_bps

    entry_side = OrderSide.BUY.value if direction is SignalDirection.LONG else OrderSide.SELL.value
    exit_side = OrderSide.SELL.value if direction is SignalDirection.LONG else OrderSide.BUY.value
    entry_fill = apply_slippage(entry_price, side=entry_side, slippage_bps=fee_safe_decimal(slippage_bps))
    exit_fill = apply_slippage(exit_price, side=exit_side, slippage_bps=fee_safe_decimal(slippage_bps))
    entry_fee = entry_fill * fee_safe_decimal(fee_bps) / Decimal("10000")
    exit_fee = exit_fill * fee_safe_decimal(fee_bps) / Decimal("10000")

    if direction is SignalDirection.LONG:
        net_pnl = (exit_fill - entry_fill) - entry_fee - exit_fee
    else:
        net_pnl = (entry_fill - exit_fill) - entry_fee - exit_fee
    return float((net_pnl / entry_fill) * Decimal("10000"))


def fee_safe_decimal(value: Decimal) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))
