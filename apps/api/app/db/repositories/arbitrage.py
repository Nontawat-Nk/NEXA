from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import delete, desc, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.db.models import ArbitrageOpportunity, Exchange, FundingRateSnapshot, MarketInstrument, OrderBookSnapshot


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class QuoteView:
    instrument_id: int
    exchange_code: str
    exchange_name: str
    symbol: str
    base_asset: str
    quote_asset: str
    contract_type: str | None
    event_time: datetime
    best_bid_price: Decimal | None
    best_bid_quantity: Decimal | None
    best_ask_price: Decimal | None
    best_ask_quantity: Decimal | None
    spread: Decimal | None
    depth_levels: int


@dataclass(frozen=True)
class FundingView:
    instrument_id: int
    funding_time: datetime
    funding_rate: Decimal
    mark_price: Decimal | None


class ArbitrageOpportunityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list_latest_quotes(self, *, max_age_seconds: int) -> list[QuoteView]:
        cutoff = utc_now() - timedelta(seconds=max_age_seconds)
        statement = (
            select(OrderBookSnapshot, MarketInstrument, Exchange)
            .join(MarketInstrument, MarketInstrument.id == OrderBookSnapshot.instrument_id)
            .join(Exchange, Exchange.id == MarketInstrument.exchange_id)
            .where(OrderBookSnapshot.event_time >= cutoff)
            .order_by(desc(OrderBookSnapshot.event_time), desc(OrderBookSnapshot.id))
        )
        rows = self.session.execute(statement).all()
        latest_by_instrument: dict[int, QuoteView] = {}
        for snapshot, instrument, exchange in rows:
            if instrument.id in latest_by_instrument:
                continue
            latest_by_instrument[instrument.id] = QuoteView(
                instrument_id=instrument.id,
                exchange_code=exchange.code,
                exchange_name=exchange.name,
                symbol=instrument.symbol,
                base_asset=instrument.base_asset,
                quote_asset=instrument.quote_asset,
                contract_type=instrument.contract_type,
                event_time=snapshot.event_time,
                best_bid_price=snapshot.best_bid_price,
                best_bid_quantity=snapshot.best_bid_quantity,
                best_ask_price=snapshot.best_ask_price,
                best_ask_quantity=snapshot.best_ask_quantity,
                spread=snapshot.spread,
                depth_levels=snapshot.depth_levels,
            )
        return list(latest_by_instrument.values())

    def list_latest_funding_rates(self, *, max_age_seconds: int) -> dict[int, FundingView]:
        cutoff = utc_now() - timedelta(seconds=max_age_seconds)
        statement = (
            select(FundingRateSnapshot)
            .where(FundingRateSnapshot.funding_time >= cutoff)
            .order_by(desc(FundingRateSnapshot.funding_time), desc(FundingRateSnapshot.id))
        )
        rows = self.session.execute(statement).scalars().all()
        latest_by_instrument: dict[int, FundingView] = {}
        for row in rows:
            if row.instrument_id in latest_by_instrument:
                continue
            latest_by_instrument[row.instrument_id] = FundingView(
                instrument_id=row.instrument_id,
                funding_time=row.funding_time,
                funding_rate=row.funding_rate,
                mark_price=row.mark_price,
            )
        return latest_by_instrument

    def replace_opportunities(self, rows: list[dict[str, Any]]) -> None:
        keys = [row["opportunity_key"] for row in rows]
        if keys:
            self.session.execute(
                delete(ArbitrageOpportunity).where(~ArbitrageOpportunity.opportunity_key.in_(keys))
            )
        else:
            self.session.execute(delete(ArbitrageOpportunity))
            return
        statement = pg_insert(ArbitrageOpportunity).values(rows)
        statement = statement.on_conflict_do_update(
            index_elements=[ArbitrageOpportunity.opportunity_key],
            set_={
                "opportunity_type": statement.excluded.opportunity_type,
                "symbol": statement.excluded.symbol,
                "path": statement.excluded.path,
                "direction": statement.excluded.direction,
                "primary_exchange": statement.excluded.primary_exchange,
                "secondary_exchange": statement.excluded.secondary_exchange,
                "execution_mode": statement.excluded.execution_mode,
                "feasible": statement.excluded.feasible,
                "rank": statement.excluded.rank,
                "as_of_time": statement.excluded.as_of_time,
                "evaluated_at": statement.excluded.evaluated_at,
                "gross_edge_bps": statement.excluded.gross_edge_bps,
                "net_edge_bps": statement.excluded.net_edge_bps,
                "fee_bps": statement.excluded.fee_bps,
                "slippage_bps": statement.excluded.slippage_bps,
                "funding_edge_bps": statement.excluded.funding_edge_bps,
                "estimated_profit_quote": statement.excluded.estimated_profit_quote,
                "reference_notional": statement.excluded.reference_notional,
                "reasons": statement.excluded.reasons,
                "legs": statement.excluded.legs,
                "metadata_json": statement.excluded.metadata_json,
                "updated_at": utc_now(),
            },
        )
        self.session.execute(statement)

    def list_ranked_opportunities(self, *, limit: int = 50, feasible_only: bool = True) -> list[ArbitrageOpportunity]:
        statement = select(ArbitrageOpportunity)
        if feasible_only:
            statement = statement.where(ArbitrageOpportunity.feasible.is_(True))
        statement = statement.order_by(
            ArbitrageOpportunity.rank,
            desc(ArbitrageOpportunity.net_edge_bps),
            ArbitrageOpportunity.opportunity_key,
        ).limit(limit)
        return self.session.execute(statement).scalars().all()
