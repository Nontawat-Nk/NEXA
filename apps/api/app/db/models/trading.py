from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, JSON, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


TRADING_NUMERIC = Numeric(36, 18)
SCORE_NUMERIC = Numeric(16, 8)


class StrategySignal(TimestampMixin, Base):
    __tablename__ = "strategy_signals"
    __table_args__ = (
        UniqueConstraint(
            "strategy",
            "instrument_id",
            "interval",
            "as_of_time",
            "signal_version",
            name="uq_strategy_signals_strategy_instrument_interval_asof_version",
        ),
        Index("ix_strategy_signals_strategy_interval_asof", "strategy", "interval", "as_of_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    signal_version: Mapped[str] = mapped_column(String(16), nullable=False)
    as_of_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    regime: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    confidence: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    entry_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    stop_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    risk_reward_ratio: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    targets: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    sizing_hint: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument = relationship("MarketInstrument")
    orders: Mapped[list["PaperOrder"]] = relationship(back_populates="signal")


class PaperOrder(TimestampMixin, Base):
    __tablename__ = "paper_orders"
    __table_args__ = (
        UniqueConstraint("signal_id", name="uq_paper_orders_signal_id"),
        Index("ix_paper_orders_strategy_status", "strategy", "status"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    signal_id: Mapped[int] = mapped_column(ForeignKey("strategy_signals.id", ondelete="CASCADE"), nullable=False)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    reference_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fill_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    gross_notional: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fee_paid: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    slippage_bps: Mapped[Decimal] = mapped_column(SCORE_NUMERIC, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    filled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    signal = relationship("StrategySignal", back_populates="orders")
    instrument = relationship("MarketInstrument")
    fills: Mapped[list["PaperFill"]] = relationship(back_populates="order")


class PaperFill(Base):
    __tablename__ = "paper_fills"
    __table_args__ = (
        Index("ix_paper_fills_order_id_filled_at", "order_id", "filled_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("paper_orders.id", ondelete="CASCADE"), nullable=False)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fill_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    gross_notional: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fee_paid: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    realized_pnl_delta: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    filled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    order = relationship("PaperOrder", back_populates="fills")
    instrument = relationship("MarketInstrument")


class PaperPosition(TimestampMixin, Base):
    __tablename__ = "paper_positions"
    __table_args__ = (
        UniqueConstraint(
            "strategy",
            "instrument_id",
            "interval",
            name="uq_paper_positions_strategy_instrument_interval",
        ),
        Index("ix_paper_positions_strategy_open_quantity", "strategy", "quantity"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    average_entry_price: Mapped[Decimal | None] = mapped_column(TRADING_NUMERIC, nullable=True)
    realized_pnl: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False, default=Decimal("0"))
    fees_paid: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False, default=Decimal("0"))
    last_fill_price: Mapped[Decimal | None] = mapped_column(TRADING_NUMERIC, nullable=True)
    last_fill_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    instrument = relationship("MarketInstrument")


class TradeJournalEntry(Base):
    __tablename__ = "trade_journal_entries"
    __table_args__ = (
        Index("ix_trade_journal_entries_event_time", "event_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    signal_id: Mapped[int] = mapped_column(ForeignKey("strategy_signals.id", ondelete="CASCADE"), nullable=False)
    order_id: Mapped[int] = mapped_column(ForeignKey("paper_orders.id", ondelete="CASCADE"), nullable=False)
    fill_id: Mapped[int] = mapped_column(ForeignKey("paper_fills.id", ondelete="CASCADE"), nullable=False)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    strategy: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fill_price: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    fee_paid: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    realized_pnl_delta: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    position_quantity_after: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)

    instrument = relationship("MarketInstrument")


__all__ = [
    "PaperFill",
    "PaperOrder",
    "PaperPosition",
    "StrategySignal",
    "TradeJournalEntry",
]
