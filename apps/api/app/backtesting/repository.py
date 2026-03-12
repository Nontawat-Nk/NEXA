from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.backtesting.types import HistoricalDataset, HistoricalFrame, HistoricalOpenBar
from app.db.models import FeatureSnapshot, MarketInstrument, OhlcvBar, RegimeState
from app.trading.types import TradingFeatureSnapshot, TradingRegimeState


def _decimal_to_float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


class BacktestRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def load_dataset(
        self,
        *,
        symbols: list[str],
        interval: str,
        start_time=None,
        end_time=None,
    ) -> HistoricalDataset:
        normalized_symbols = [symbol.upper() for symbol in symbols]
        snapshot_statement = (
            select(FeatureSnapshot, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == FeatureSnapshot.instrument_id)
            .where(
                FeatureSnapshot.interval == interval,
                MarketInstrument.symbol.in_(normalized_symbols),
            )
            .order_by(FeatureSnapshot.as_of_time, MarketInstrument.symbol)
        )
        if start_time is not None:
            snapshot_statement = snapshot_statement.where(FeatureSnapshot.as_of_time >= start_time)
        if end_time is not None:
            snapshot_statement = snapshot_statement.where(FeatureSnapshot.as_of_time <= end_time)
        snapshot_rows = self.session.execute(snapshot_statement).all()
        if not snapshot_rows:
            return HistoricalDataset(interval=interval, frames=[])

        timestamps = sorted({row[0].as_of_time for row in snapshot_rows})
        min_time = timestamps[0]
        max_time = timestamps[-1]

        regime_statement = select(RegimeState).where(RegimeState.interval == interval).order_by(RegimeState.as_of_time)
        if end_time is not None:
            regime_statement = regime_statement.where(RegimeState.as_of_time <= end_time)
        regime_rows = self.session.execute(regime_statement).scalars().all()
        regimes_by_time = {row.as_of_time: self._to_regime_state(row) for row in regime_rows}

        open_bar_statement = (
            select(OhlcvBar, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == OhlcvBar.instrument_id)
            .where(
                OhlcvBar.interval == interval,
                MarketInstrument.symbol.in_(normalized_symbols),
                OhlcvBar.open_time >= min_time,
                OhlcvBar.open_time <= max_time,
            )
            .order_by(OhlcvBar.open_time, MarketInstrument.symbol)
        )
        open_bar_rows = self.session.execute(open_bar_statement).all()
        open_bars: dict[tuple, HistoricalOpenBar] = {}
        for bar, instrument in open_bar_rows:
            open_bars[(bar.open_time, instrument.symbol)] = HistoricalOpenBar(
                instrument_id=instrument.id,
                symbol=instrument.symbol,
                interval=bar.interval,
                open_time=bar.open_time,
                close_time=bar.close_time,
                open_price=bar.open_price,
            )

        snapshots_by_time: dict = defaultdict(list)
        for snapshot_row, instrument in snapshot_rows:
            snapshots_by_time[snapshot_row.as_of_time].append(self._to_feature_snapshot(snapshot_row, instrument))

        frames: list[HistoricalFrame] = []
        latest_regime: TradingRegimeState | None = None
        for timestamp in timestamps:
            if timestamp in regimes_by_time:
                latest_regime = regimes_by_time[timestamp]
            close_snapshots = snapshots_by_time[timestamp]
            frame_open_bars = {
                snapshot.symbol: open_bars[(timestamp, snapshot.symbol)]
                for snapshot in close_snapshots
                if (timestamp, snapshot.symbol) in open_bars
            }
            frames.append(
                HistoricalFrame(
                    timestamp=timestamp,
                    interval=interval,
                    snapshots=close_snapshots,
                    regime=latest_regime,
                    open_bars=frame_open_bars,
                )
            )
        return HistoricalDataset(interval=interval, frames=frames)

    def _to_feature_snapshot(self, row: FeatureSnapshot, instrument: MarketInstrument) -> TradingFeatureSnapshot:
        return TradingFeatureSnapshot(
            instrument_id=instrument.id,
            symbol=instrument.symbol,
            interval=row.interval,
            as_of_time=row.as_of_time,
            feature_version=row.feature_version,
            close_price=row.close_price,
            trend_sma_20_gap_bps=_decimal_to_float(row.trend_sma_20_gap_bps),
            trend_sma_50_gap_bps=_decimal_to_float(row.trend_sma_50_gap_bps),
            trend_ema_21_slope_bps=_decimal_to_float(row.trend_ema_21_slope_bps),
            momentum_return_1_bps=_decimal_to_float(row.momentum_return_1_bps),
            momentum_return_5_bps=_decimal_to_float(row.momentum_return_5_bps),
            momentum_return_20_bps=_decimal_to_float(row.momentum_return_20_bps),
            momentum_rsi_14=_decimal_to_float(row.momentum_rsi_14),
            volatility_realized_20=_decimal_to_float(row.volatility_realized_20),
            volatility_atr_14_bps=_decimal_to_float(row.volatility_atr_14_bps),
            volatility_range_20_bps=_decimal_to_float(row.volatility_range_20_bps),
            micro_spread_bps=_decimal_to_float(row.micro_spread_bps),
            micro_orderbook_imbalance_top5=_decimal_to_float(row.micro_orderbook_imbalance_top5),
            micro_trade_imbalance_50=_decimal_to_float(row.micro_trade_imbalance_50),
            derivatives_funding_rate=_decimal_to_float(row.derivatives_funding_rate),
            derivatives_open_interest_change_1_pct=_decimal_to_float(row.derivatives_open_interest_change_1_pct),
            derivatives_open_interest_value=_decimal_to_float(row.derivatives_open_interest_value),
            flow_taker_buy_ratio_20=_decimal_to_float(row.flow_taker_buy_ratio_20),
        )

    def _to_regime_state(self, row: RegimeState) -> TradingRegimeState:
        return TradingRegimeState(
            interval=row.interval,
            feature_version=row.feature_version,
            as_of_time=row.as_of_time,
            regime=row.regime,
            confidence=float(row.confidence),
            trend_score=float(row.trend_score),
            momentum_score=float(row.momentum_score),
            volatility_score=float(row.volatility_score),
            breadth_score=float(row.breadth_score),
            leverage_score=float(row.leverage_score),
            liquidity_score=float(row.liquidity_score),
        )
