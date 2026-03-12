from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, JSON, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


RISK_NUMERIC = Numeric(24, 10)
TRADING_NUMERIC = Numeric(36, 18)


class RiskEvent(TimestampMixin, Base):
    __tablename__ = "risk_events"
    __table_args__ = (
        UniqueConstraint("signal_id", name="uq_risk_events_signal_id"),
        Index("ix_risk_events_decision_event_time", "decision", "event_time"),
        Index("ix_risk_events_strategy_event_time", "strategy", "event_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    signal_id: Mapped[int] = mapped_column(ForeignKey("strategy_signals.id", ondelete="CASCADE"), nullable=False)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_notional_fraction: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    approved_notional_fraction: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    requested_quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    approved_quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    gross_exposure_after: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    symbol_exposure_after: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    strategy_exposure_after: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    correlation_bucket: Mapped[str] = mapped_column(String(64), nullable=False)
    correlation_exposure_after: Mapped[Decimal] = mapped_column(RISK_NUMERIC, nullable=False)
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument = relationship("MarketInstrument")
    signal = relationship("StrategySignal")


__all__ = ["RiskEvent"]
