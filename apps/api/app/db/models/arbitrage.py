from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, DateTime, Index, Integer, JSON, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


ARBITRAGE_NUMERIC = Numeric(24, 10)
TRADING_NUMERIC = Numeric(36, 18)


class ArbitrageOpportunity(TimestampMixin, Base):
    __tablename__ = "arbitrage_opportunities"
    __table_args__ = (
        UniqueConstraint("opportunity_key", name="uq_arbitrage_opportunities_opportunity_key"),
        Index("ix_arbitrage_opportunities_rank", "rank"),
        Index("ix_arbitrage_opportunities_type_net_edge", "opportunity_type", "net_edge_bps"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    opportunity_key: Mapped[str] = mapped_column(String(255), nullable=False)
    opportunity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    path: Mapped[str] = mapped_column(String(255), nullable=False)
    direction: Mapped[str] = mapped_column(String(64), nullable=False)
    primary_exchange: Mapped[str] = mapped_column(String(64), nullable=False)
    secondary_exchange: Mapped[str | None] = mapped_column(String(64), nullable=True)
    execution_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    feasible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    as_of_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    gross_edge_bps: Mapped[Decimal] = mapped_column(ARBITRAGE_NUMERIC, nullable=False)
    net_edge_bps: Mapped[Decimal] = mapped_column(ARBITRAGE_NUMERIC, nullable=False)
    fee_bps: Mapped[Decimal] = mapped_column(ARBITRAGE_NUMERIC, nullable=False)
    slippage_bps: Mapped[Decimal] = mapped_column(ARBITRAGE_NUMERIC, nullable=False)
    funding_edge_bps: Mapped[Decimal] = mapped_column(ARBITRAGE_NUMERIC, nullable=False, default=Decimal("0"))
    estimated_profit_quote: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    reference_notional: Mapped[Decimal] = mapped_column(TRADING_NUMERIC, nullable=False)
    reasons: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    legs: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


__all__ = ["ArbitrageOpportunity"]
