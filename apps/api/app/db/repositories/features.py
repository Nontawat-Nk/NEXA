from __future__ import annotations

from decimal import Decimal
from typing import Sequence

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, selectinload

from app.db.models import FeatureSnapshot, FundingRateSnapshot, MarketInstrument, MarketTrade, OhlcvBar, OpenInterestSnapshot, OrderBookSnapshot, RegimeState
from app.features.constants import FEATURE_BAR_LOOKBACK, ORDERBOOK_LEVEL_LOOKBACK, OPEN_INTEREST_LOOKBACK, TRADE_LOOKBACK
from app.features.helpers import to_decimal
from app.features.types import (
    CandleInput,
    ComputedFeatureSnapshot,
    ComputedRegimeState,
    FeatureInputBundle,
    FundingRateInput,
    OpenInterestInput,
    OrderBookLevelInput,
    OrderBookSnapshotInput,
    TradeInput,
)


def _decimal_to_float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


class FeatureStoreRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_instruments(self, symbols: Sequence[str] | None = None) -> list[tuple[int, str]]:
        statement = select(MarketInstrument.id, MarketInstrument.symbol).order_by(MarketInstrument.symbol)
        if symbols:
            statement = statement.where(MarketInstrument.symbol.in_([symbol.upper() for symbol in symbols]))
        return [(instrument_id, symbol) for instrument_id, symbol in self.session.execute(statement).all()]

    def load_feature_input_bundle(self, instrument_id: int, symbol: str, interval: str) -> FeatureInputBundle | None:
        candle_rows = (
            self.session.execute(
                select(OhlcvBar)
                .where(
                    OhlcvBar.instrument_id == instrument_id,
                    OhlcvBar.interval == interval,
                    OhlcvBar.is_closed.is_(True),
                )
                .order_by(desc(OhlcvBar.close_time))
                .limit(FEATURE_BAR_LOOKBACK)
            )
            .scalars()
            .all()
        )
        if not candle_rows:
            return None
        candle_rows = list(reversed(candle_rows))
        candles = [
            CandleInput(
                open_time=row.open_time,
                close_time=row.close_time,
                open_price=float(row.open_price),
                high_price=float(row.high_price),
                low_price=float(row.low_price),
                close_price=float(row.close_price),
                volume=float(row.volume),
                quote_volume=float(row.quote_volume),
                taker_buy_quote_volume=float(row.taker_buy_quote_volume),
                is_closed=row.is_closed,
            )
            for row in candle_rows
        ]
        as_of_time = candles[-1].close_time

        trade_rows = (
            self.session.execute(
                select(MarketTrade)
                .where(
                    MarketTrade.instrument_id == instrument_id,
                    MarketTrade.trade_time <= as_of_time,
                )
                .order_by(desc(MarketTrade.trade_time))
                .limit(TRADE_LOOKBACK)
            )
            .scalars()
            .all()
        )
        trades = [
            TradeInput(
                trade_time=row.trade_time,
                price=float(row.price),
                quantity=float(row.quantity),
                quote_quantity=float(row.quote_quantity),
                is_buyer_maker=row.is_buyer_maker,
            )
            for row in reversed(trade_rows)
        ]

        order_book_row = (
            self.session.execute(
                select(OrderBookSnapshot)
                .options(selectinload(OrderBookSnapshot.levels))
                .where(
                    OrderBookSnapshot.instrument_id == instrument_id,
                    OrderBookSnapshot.event_time <= as_of_time,
                )
                .order_by(desc(OrderBookSnapshot.event_time), desc(OrderBookSnapshot.final_update_id))
                .limit(1)
            )
            .scalars()
            .one_or_none()
        )
        order_book = None
        if order_book_row is not None:
            levels = sorted(order_book_row.levels, key=lambda level: (level.side, level.level_index))
            order_book = OrderBookSnapshotInput(
                event_time=order_book_row.event_time,
                best_bid_price=_decimal_to_float(order_book_row.best_bid_price),
                best_bid_quantity=_decimal_to_float(order_book_row.best_bid_quantity),
                best_ask_price=_decimal_to_float(order_book_row.best_ask_price),
                best_ask_quantity=_decimal_to_float(order_book_row.best_ask_quantity),
                levels=[
                    OrderBookLevelInput(
                        side=level.side,
                        level_index=level.level_index,
                        price=float(level.price),
                        quantity=float(level.quantity),
                    )
                    for level in levels
                    if level.level_index < ORDERBOOK_LEVEL_LOOKBACK
                ],
            )

        funding_row = (
            self.session.execute(
                select(FundingRateSnapshot)
                .where(
                    FundingRateSnapshot.instrument_id == instrument_id,
                    FundingRateSnapshot.funding_time <= as_of_time,
                )
                .order_by(desc(FundingRateSnapshot.funding_time))
                .limit(1)
            )
            .scalars()
            .one_or_none()
        )
        funding_rate = None
        if funding_row is not None:
            funding_rate = FundingRateInput(
                funding_time=funding_row.funding_time,
                funding_rate=float(funding_row.funding_rate),
                mark_price=_decimal_to_float(funding_row.mark_price),
            )

        open_interest_rows = (
            self.session.execute(
                select(OpenInterestSnapshot)
                .where(
                    OpenInterestSnapshot.instrument_id == instrument_id,
                    OpenInterestSnapshot.snapshot_time <= as_of_time,
                )
                .order_by(desc(OpenInterestSnapshot.snapshot_time))
                .limit(OPEN_INTEREST_LOOKBACK)
            )
            .scalars()
            .all()
        )
        open_interest = [
            OpenInterestInput(
                snapshot_time=row.snapshot_time,
                open_interest=float(row.open_interest),
                open_interest_value=_decimal_to_float(row.open_interest_value),
            )
            for row in reversed(open_interest_rows)
        ]

        return FeatureInputBundle(
            instrument_id=instrument_id,
            symbol=symbol,
            interval=interval,
            candles=candles,
            trades=trades,
            order_book=order_book,
            funding_rate=funding_rate,
            open_interest=open_interest,
        )

    def upsert_feature_snapshot(self, snapshot: ComputedFeatureSnapshot) -> None:
        row = {
            "instrument_id": snapshot.instrument_id,
            "interval": snapshot.interval,
            "feature_version": snapshot.feature_version,
            "as_of_time": snapshot.as_of_time,
            "source_bar_open_time": snapshot.source_bar_open_time,
            "source_bar_close_time": snapshot.source_bar_close_time,
            "close_price": to_decimal(snapshot.close_price, places=10),
            "input_bar_count": snapshot.input_bar_count,
            "input_trade_count": snapshot.input_trade_count,
            "input_orderbook_levels": snapshot.input_orderbook_levels,
        }
        for name, value in snapshot.features.items():
            row[name] = to_decimal(value, places=10)

        statement = pg_insert(FeatureSnapshot).values(row)
        statement = statement.on_conflict_do_update(
            index_elements=[
                FeatureSnapshot.instrument_id,
                FeatureSnapshot.interval,
                FeatureSnapshot.as_of_time,
                FeatureSnapshot.feature_version,
            ],
            set_={
                "source_bar_open_time": statement.excluded.source_bar_open_time,
                "source_bar_close_time": statement.excluded.source_bar_close_time,
                "close_price": statement.excluded.close_price,
                "trend_sma_20_gap_bps": statement.excluded.trend_sma_20_gap_bps,
                "trend_sma_50_gap_bps": statement.excluded.trend_sma_50_gap_bps,
                "trend_ema_21_slope_bps": statement.excluded.trend_ema_21_slope_bps,
                "momentum_return_1_bps": statement.excluded.momentum_return_1_bps,
                "momentum_return_5_bps": statement.excluded.momentum_return_5_bps,
                "momentum_return_20_bps": statement.excluded.momentum_return_20_bps,
                "momentum_rsi_14": statement.excluded.momentum_rsi_14,
                "volatility_realized_20": statement.excluded.volatility_realized_20,
                "volatility_atr_14_bps": statement.excluded.volatility_atr_14_bps,
                "volatility_range_20_bps": statement.excluded.volatility_range_20_bps,
                "micro_spread_bps": statement.excluded.micro_spread_bps,
                "micro_orderbook_imbalance_top5": statement.excluded.micro_orderbook_imbalance_top5,
                "micro_trade_imbalance_50": statement.excluded.micro_trade_imbalance_50,
                "derivatives_funding_rate": statement.excluded.derivatives_funding_rate,
                "derivatives_open_interest_change_1_pct": statement.excluded.derivatives_open_interest_change_1_pct,
                "derivatives_open_interest_value": statement.excluded.derivatives_open_interest_value,
                "flow_taker_buy_ratio_20": statement.excluded.flow_taker_buy_ratio_20,
                "input_bar_count": statement.excluded.input_bar_count,
                "input_trade_count": statement.excluded.input_trade_count,
                "input_orderbook_levels": statement.excluded.input_orderbook_levels,
            },
        )
        self.session.execute(statement)

    def upsert_regime_state(self, regime_state: ComputedRegimeState) -> None:
        row = {
            "interval": regime_state.interval,
            "feature_version": regime_state.feature_version,
            "as_of_time": regime_state.as_of_time,
            "regime": regime_state.regime,
            "confidence": to_decimal(regime_state.confidence, places=8),
            "trend_score": to_decimal(regime_state.trend_score, places=8),
            "momentum_score": to_decimal(regime_state.momentum_score, places=8),
            "volatility_score": to_decimal(regime_state.volatility_score, places=8),
            "breadth_score": to_decimal(regime_state.breadth_score, places=8),
            "leverage_score": to_decimal(regime_state.leverage_score, places=8),
            "liquidity_score": to_decimal(regime_state.liquidity_score, places=8),
            "instrument_count": regime_state.instrument_count,
            "leader_symbol": regime_state.leader_symbol,
            "reason_bundle": [
                {
                    "key": reason.key,
                    "value": reason.value,
                    "threshold": reason.threshold,
                    "comparison": reason.comparison,
                    "message": reason.message,
                }
                for reason in regime_state.reason_bundle
            ],
        }

        statement = pg_insert(RegimeState).values(row)
        statement = statement.on_conflict_do_update(
            index_elements=[RegimeState.interval, RegimeState.as_of_time, RegimeState.feature_version],
            set_={
                "regime": statement.excluded.regime,
                "confidence": statement.excluded.confidence,
                "trend_score": statement.excluded.trend_score,
                "momentum_score": statement.excluded.momentum_score,
                "volatility_score": statement.excluded.volatility_score,
                "breadth_score": statement.excluded.breadth_score,
                "leverage_score": statement.excluded.leverage_score,
                "liquidity_score": statement.excluded.liquidity_score,
                "instrument_count": statement.excluded.instrument_count,
                "leader_symbol": statement.excluded.leader_symbol,
                "reason_bundle": statement.excluded.reason_bundle,
            },
        )
        self.session.execute(statement)

    def get_latest_feature_snapshot(self, symbol: str, interval: str) -> tuple[FeatureSnapshot, MarketInstrument] | None:
        statement = (
            select(FeatureSnapshot, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == FeatureSnapshot.instrument_id)
            .where(
                MarketInstrument.symbol == symbol.upper(),
                FeatureSnapshot.interval == interval,
            )
            .order_by(desc(FeatureSnapshot.as_of_time), desc(FeatureSnapshot.id))
            .limit(1)
        )
        row = self.session.execute(statement).one_or_none()
        if row is None:
            return None
        return row[0], row[1]

    def get_feature_snapshot_at_or_before(
        self,
        *,
        symbol: str,
        interval: str,
        as_of_time,
    ) -> tuple[FeatureSnapshot, MarketInstrument] | None:
        statement = (
            select(FeatureSnapshot, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == FeatureSnapshot.instrument_id)
            .where(
                MarketInstrument.symbol == symbol.upper(),
                FeatureSnapshot.interval == interval,
                FeatureSnapshot.as_of_time <= as_of_time,
            )
            .order_by(desc(FeatureSnapshot.as_of_time), desc(FeatureSnapshot.id))
            .limit(1)
        )
        row = self.session.execute(statement).one_or_none()
        if row is None:
            return None
        return row[0], row[1]

    def get_latest_regime_state(self, interval: str) -> RegimeState | None:
        statement = (
            select(RegimeState)
            .where(RegimeState.interval == interval)
            .order_by(desc(RegimeState.as_of_time), desc(RegimeState.id))
            .limit(1)
        )
        return self.session.execute(statement).scalars().one_or_none()

    def get_regime_state_at_or_before(self, interval: str, as_of_time) -> RegimeState | None:
        statement = (
            select(RegimeState)
            .where(
                RegimeState.interval == interval,
                RegimeState.as_of_time <= as_of_time,
            )
            .order_by(desc(RegimeState.as_of_time), desc(RegimeState.id))
            .limit(1)
        )
        return self.session.execute(statement).scalars().one_or_none()
