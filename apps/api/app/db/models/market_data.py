from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


PRICE_NUMERIC = Numeric(36, 18)
QUANTITY_NUMERIC = Numeric(36, 18)


class Exchange(TimestampMixin, Base):
    __tablename__ = "exchanges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)

    instruments: Mapped[list["MarketInstrument"]] = relationship(back_populates="exchange")


class MarketInstrument(TimestampMixin, Base):
    __tablename__ = "market_instruments"
    __table_args__ = (
        UniqueConstraint("exchange_id", "symbol", name="uq_market_instruments_exchange_id_symbol"),
        Index("ix_market_instruments_exchange_id_status", "exchange_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    exchange_id: Mapped[int] = mapped_column(ForeignKey("exchanges.id", ondelete="CASCADE"), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    base_asset: Mapped[str] = mapped_column(String(32), nullable=False)
    quote_asset: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    contract_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    price_precision: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_precision: Mapped[int] = mapped_column(Integer, nullable=False)
    tick_size: Mapped[Decimal | None] = mapped_column(PRICE_NUMERIC, nullable=True)
    step_size: Mapped[Decimal | None] = mapped_column(QUANTITY_NUMERIC, nullable=True)
    onboard_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    exchange: Mapped[Exchange] = relationship(back_populates="instruments")
    ohlcv_bars: Mapped[list["OhlcvBar"]] = relationship(back_populates="instrument")
    trades: Mapped[list["MarketTrade"]] = relationship(back_populates="instrument")
    order_book_snapshots: Mapped[list["OrderBookSnapshot"]] = relationship(back_populates="instrument")
    funding_rate_snapshots: Mapped[list["FundingRateSnapshot"]] = relationship(back_populates="instrument")
    open_interest_snapshots: Mapped[list["OpenInterestSnapshot"]] = relationship(back_populates="instrument")


class OhlcvBar(Base):
    __tablename__ = "ohlcv_bars"
    __table_args__ = (
        UniqueConstraint("instrument_id", "interval", "open_time", name="uq_ohlcv_bars_instrument_id_interval_open_time"),
        Index("ix_ohlcv_bars_instrument_id_interval_open_time", "instrument_id", "interval", "open_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    interval: Mapped[str] = mapped_column(String(16), nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    close_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open_price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    high_price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    low_price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    close_price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    volume: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    quote_volume: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    trade_count: Mapped[int] = mapped_column(Integer, nullable=False)
    taker_buy_base_volume: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    taker_buy_quote_volume: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_event_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument: Mapped[MarketInstrument] = relationship(back_populates="ohlcv_bars")


class MarketTrade(Base):
    __tablename__ = "market_trades"
    __table_args__ = (
        UniqueConstraint("instrument_id", "trade_id", name="uq_market_trades_instrument_id_trade_id"),
        Index("ix_market_trades_instrument_id_trade_time", "instrument_id", "trade_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    trade_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    trade_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    quote_quantity: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    is_buyer_maker: Mapped[bool] = mapped_column(Boolean, nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument: Mapped[MarketInstrument] = relationship(back_populates="trades")


class OrderBookSnapshot(Base):
    __tablename__ = "order_book_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "final_update_id",
            name="uq_order_book_snapshots_instrument_id_final_update_id",
        ),
        Index("ix_order_book_snapshots_instrument_id_event_time", "instrument_id", "event_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    transaction_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_update_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    final_update_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    previous_final_update_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    best_bid_price: Mapped[Decimal | None] = mapped_column(PRICE_NUMERIC, nullable=True)
    best_bid_quantity: Mapped[Decimal | None] = mapped_column(QUANTITY_NUMERIC, nullable=True)
    best_ask_price: Mapped[Decimal | None] = mapped_column(PRICE_NUMERIC, nullable=True)
    best_ask_quantity: Mapped[Decimal | None] = mapped_column(QUANTITY_NUMERIC, nullable=True)
    spread: Mapped[Decimal | None] = mapped_column(PRICE_NUMERIC, nullable=True)
    depth_levels: Mapped[int] = mapped_column(Integer, nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument: Mapped[MarketInstrument] = relationship(back_populates="order_book_snapshots")
    levels: Mapped[list["OrderBookLevel"]] = relationship(back_populates="snapshot", cascade="all, delete-orphan")


class OrderBookLevel(Base):
    __tablename__ = "order_book_levels"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "side", "level_index", name="uq_order_book_levels_snapshot_id_side_level_index"),
        Index("ix_order_book_levels_snapshot_id_side", "snapshot_id", "side"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[int] = mapped_column(ForeignKey("order_book_snapshots.id", ondelete="CASCADE"), nullable=False)
    side: Mapped[str] = mapped_column(String(4), nullable=False)
    level_index: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    notional: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)

    snapshot: Mapped[OrderBookSnapshot] = relationship(back_populates="levels")


class FundingRateSnapshot(Base):
    __tablename__ = "funding_rate_snapshots"
    __table_args__ = (
        UniqueConstraint("instrument_id", "funding_time", name="uq_funding_rate_snapshots_instrument_id_funding_time"),
        Index("ix_funding_rate_snapshots_instrument_id_funding_time", "instrument_id", "funding_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    funding_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    funding_rate: Mapped[Decimal] = mapped_column(PRICE_NUMERIC, nullable=False)
    mark_price: Mapped[Decimal | None] = mapped_column(PRICE_NUMERIC, nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument: Mapped[MarketInstrument] = relationship(back_populates="funding_rate_snapshots")


class OpenInterestSnapshot(Base):
    __tablename__ = "open_interest_snapshots"
    __table_args__ = (
        UniqueConstraint("instrument_id", "period", "snapshot_time", name="uq_open_interest_snapshots_instrument_id_period_snapshot_time"),
        Index("ix_open_interest_snapshots_instrument_id_snapshot_time", "instrument_id", "snapshot_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("market_instruments.id", ondelete="CASCADE"), nullable=False)
    period: Mapped[str] = mapped_column(String(16), nullable=False)
    snapshot_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open_interest: Mapped[Decimal] = mapped_column(QUANTITY_NUMERIC, nullable=False)
    open_interest_value: Mapped[Decimal | None] = mapped_column(QUANTITY_NUMERIC, nullable=True)
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    instrument: Mapped[MarketInstrument] = relationship(back_populates="open_interest_snapshots")


__all__ = [
    "Exchange",
    "FundingRateSnapshot",
    "MarketInstrument",
    "MarketTrade",
    "OhlcvBar",
    "OpenInterestSnapshot",
    "OrderBookLevel",
    "OrderBookSnapshot",
]
