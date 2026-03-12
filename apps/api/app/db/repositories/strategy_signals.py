from __future__ import annotations

from decimal import Decimal

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.db.models import FeatureSnapshot, MarketInstrument, RegimeState, StrategySignal
from app.db.repositories.features import FeatureStoreRepository
from app.trading.types import (
    PersistedStrategySignal,
    SignalReason,
    SignalTarget,
    SizingHint,
    StrategyName,
    StrategySignalPayload,
    TradingFeatureSnapshot,
    TradingRegimeState,
)


def _decimal_or_none(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


class StrategySignalRepository:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.feature_repository = FeatureStoreRepository(session)

    def list_latest_feature_snapshots(self, interval: str, symbols: list[str] | None = None) -> list[TradingFeatureSnapshot]:
        snapshots: list[TradingFeatureSnapshot] = []
        for instrument_id, symbol in self.feature_repository.list_instruments(symbols):
            row = self.feature_repository.get_latest_feature_snapshot(symbol, interval)
            if row is None:
                continue
            snapshot, instrument = row
            snapshots.append(
                TradingFeatureSnapshot(
                    instrument_id=instrument.id,
                    symbol=instrument.symbol,
                    interval=snapshot.interval,
                    as_of_time=snapshot.as_of_time,
                    feature_version=snapshot.feature_version,
                    close_price=snapshot.close_price,
                    trend_sma_20_gap_bps=_decimal_or_none(snapshot.trend_sma_20_gap_bps),
                    trend_sma_50_gap_bps=_decimal_or_none(snapshot.trend_sma_50_gap_bps),
                    trend_ema_21_slope_bps=_decimal_or_none(snapshot.trend_ema_21_slope_bps),
                    momentum_return_1_bps=_decimal_or_none(snapshot.momentum_return_1_bps),
                    momentum_return_5_bps=_decimal_or_none(snapshot.momentum_return_5_bps),
                    momentum_return_20_bps=_decimal_or_none(snapshot.momentum_return_20_bps),
                    momentum_rsi_14=_decimal_or_none(snapshot.momentum_rsi_14),
                    volatility_realized_20=_decimal_or_none(snapshot.volatility_realized_20),
                    volatility_atr_14_bps=_decimal_or_none(snapshot.volatility_atr_14_bps),
                    volatility_range_20_bps=_decimal_or_none(snapshot.volatility_range_20_bps),
                    micro_spread_bps=_decimal_or_none(snapshot.micro_spread_bps),
                    micro_orderbook_imbalance_top5=_decimal_or_none(snapshot.micro_orderbook_imbalance_top5),
                    micro_trade_imbalance_50=_decimal_or_none(snapshot.micro_trade_imbalance_50),
                    derivatives_funding_rate=_decimal_or_none(snapshot.derivatives_funding_rate),
                    derivatives_open_interest_change_1_pct=_decimal_or_none(snapshot.derivatives_open_interest_change_1_pct),
                    derivatives_open_interest_value=_decimal_or_none(snapshot.derivatives_open_interest_value),
                    flow_taker_buy_ratio_20=_decimal_or_none(snapshot.flow_taker_buy_ratio_20),
                )
            )
        return snapshots

    def get_latest_regime_context(self, interval: str) -> TradingRegimeState | None:
        row = self.feature_repository.get_latest_regime_state(interval)
        if row is None:
            return None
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

    def upsert_signal(self, payload: StrategySignalPayload) -> PersistedStrategySignal:
        instrument_id = self._instrument_id_for_symbol(payload.symbol)
        row = {
            "instrument_id": instrument_id,
            "strategy": payload.strategy.value,
            "market_type": payload.market_type.value,
            "interval": payload.interval,
            "signal_version": payload.signal_version,
            "as_of_time": payload.as_of_time,
            "regime": payload.regime,
            "direction": payload.direction.value,
            "confidence": payload.confidence,
            "entry_price": payload.entry,
            "stop_price": payload.stop,
            "risk_reward_ratio": payload.rr,
            "reasons": [
                {
                    "code": reason.code,
                    "message": reason.message,
                    "metric": reason.metric,
                    "value": reason.value,
                    "threshold": reason.threshold,
                    "comparison": reason.comparison,
                }
                for reason in payload.reasons
            ],
            "targets": [
                {"label": target.label, "price": str(target.price)}
                for target in payload.targets
            ],
            "sizing_hint": {
                "notional_fraction": str(payload.sizing_hint.notional_fraction),
                "max_position_fraction": str(payload.sizing_hint.max_position_fraction),
                "risk_fraction": str(payload.sizing_hint.risk_fraction),
            },
        }
        statement = pg_insert(StrategySignal).values(row)
        statement = statement.on_conflict_do_update(
            index_elements=[
                StrategySignal.strategy,
                StrategySignal.instrument_id,
                StrategySignal.interval,
                StrategySignal.as_of_time,
                StrategySignal.signal_version,
            ],
            set_={
                "market_type": statement.excluded.market_type,
                "regime": statement.excluded.regime,
                "direction": statement.excluded.direction,
                "confidence": statement.excluded.confidence,
                "entry_price": statement.excluded.entry_price,
                "stop_price": statement.excluded.stop_price,
                "risk_reward_ratio": statement.excluded.risk_reward_ratio,
                "reasons": statement.excluded.reasons,
                "targets": statement.excluded.targets,
                "sizing_hint": statement.excluded.sizing_hint,
            },
        ).returning(StrategySignal.id)
        signal_id = int(self.session.execute(statement).scalar_one())
        return PersistedStrategySignal(id=signal_id, instrument_id=instrument_id, payload=payload)

    def list_latest_signals(
        self,
        *,
        limit: int = 50,
        strategy: StrategyName | None = None,
        symbol: str | None = None,
    ) -> list[tuple[StrategySignal, MarketInstrument]]:
        statement = (
            select(StrategySignal, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == StrategySignal.instrument_id)
            .order_by(desc(StrategySignal.as_of_time), desc(StrategySignal.id))
            .limit(limit)
        )
        if strategy is not None:
            statement = statement.where(StrategySignal.strategy == strategy.value)
        if symbol is not None:
            statement = statement.where(MarketInstrument.symbol == symbol.upper())
        rows = self.session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]

    def _instrument_id_for_symbol(self, symbol: str) -> int:
        statement = select(MarketInstrument.id).where(MarketInstrument.symbol == symbol.upper()).limit(1)
        instrument_id = self.session.execute(statement).scalar_one()
        return int(instrument_id)
