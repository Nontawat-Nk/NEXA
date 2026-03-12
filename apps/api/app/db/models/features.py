from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


FEATURE_NUMERIC = Numeric(24, 10)
SCORE_NUMERIC = Numeric(16, 8)


class FeatureSnapshot(TimestampMixin, Base):
    __tablename__ = "feature_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "interval",
            "as_of_time",
            "feature_version",
            name="uq_feature_snapshots_instrument_interval_asof_version",
        ),
        Index("ix_feature_snapshots_instrument_interval_asof", "instrument_id", "interval", "as_of_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    feature_version: Mapped[str] = mapped_column(String(16), nullable=False)
    as_of_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_bar_open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_bar_close_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    close_price: Mapped[Decimal] = mapped_column(FEATURE_NUMERIC, nullable=False)
    trend_sma_20_gap_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    trend_sma_50_gap_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    trend_ema_21_slope_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    momentum_return_1_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    momentum_return_5_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    momentum_return_20_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    momentum_rsi_14: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    volatility_realized_20: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    volatility_atr_14_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    volatility_range_20_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    micro_spread_bps: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    micro_orderbook_imbalance_top5: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    micro_trade_imbalance_50: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    derivatives_funding_rate: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    derivatives_open_interest_change_1_pct: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    derivatives_open_interest_value: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    flow_taker_buy_ratio_20: Mapped[Decimal | None] = mapped_column(FEATURE_NUMERIC, nullable=True)
    input_bar_count: Mapped[int] = mapped_column(Integer, nullable=False)
    input_trade_count: Mapped[int] = mapped_column(Integer, nullable=False)
    input_orderbook_levels: Mapped[int] = mapped_column(Integer, nullable=False)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument = relationship("MarketInstrument")


class RegimeState(TimestampMixin, Base):
    __tablename__ = "regime_states"
    __table_args__ = (
        UniqueConstraint(
            "interval",
            "as_of_time",
            "feature_version",
            name="uq_regime_states_interval_asof_version",
        ),
        Index("ix_regime_states_interval_asof", "interval", "as_of_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    feature_version: Mapped[str] = mapped_column(String(16), nullable=False)
    as_of_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    regime: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    trend_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    momentum_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    volatility_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    breadth_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    leverage_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    liquidity_score: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    instrument_count: Mapped[int] = mapped_column(Integer, nullable=False)
    leader_symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    reason_bundle: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


__all__ = ["FeatureSnapshot", "RegimeState"]
