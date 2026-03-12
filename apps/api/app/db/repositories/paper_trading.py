from __future__ import annotations

from decimal import Decimal

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.db.models import FeatureSnapshot, MarketInstrument, PaperFill, PaperOrder, PaperPosition, TradeJournalEntry


class PaperTradingRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def signal_has_order(self, signal_id: int) -> bool:
        statement = select(PaperOrder.id).where(PaperOrder.signal_id == signal_id).limit(1)
        return self.session.execute(statement).scalar_one_or_none() is not None

    def get_position(self, *, strategy: str, instrument_id: int, interval: str) -> PaperPosition | None:
        statement = (
            select(PaperPosition)
            .where(
                PaperPosition.strategy == strategy,
                PaperPosition.instrument_id == instrument_id,
                PaperPosition.interval == interval,
            )
            .limit(1)
        )
        return self.session.execute(statement).scalars().one_or_none()

    def save_position(
        self,
        *,
        strategy: str,
        market_type: str,
        instrument_id: int,
        interval: str,
        quantity: Decimal,
        average_entry_price: Decimal | None,
        realized_pnl: Decimal,
        fees_paid: Decimal,
        last_fill_price: Decimal | None,
        last_fill_at,
    ) -> PaperPosition:
        position = self.get_position(strategy=strategy, instrument_id=instrument_id, interval=interval)
        if position is None:
            position = PaperPosition(
                strategy=strategy,
                market_type=market_type,
                instrument_id=instrument_id,
                interval=interval,
                quantity=quantity,
                average_entry_price=average_entry_price,
                realized_pnl=realized_pnl,
                fees_paid=fees_paid,
                last_fill_price=last_fill_price,
                last_fill_at=last_fill_at,
            )
            self.session.add(position)
        else:
            position.market_type = market_type
            position.quantity = quantity
            position.average_entry_price = average_entry_price
            position.realized_pnl = realized_pnl
            position.fees_paid = fees_paid
            position.last_fill_price = last_fill_price
            position.last_fill_at = last_fill_at
        self.session.flush()
        return position

    def create_order(
        self,
        *,
        signal_id: int,
        instrument_id: int,
        strategy: str,
        market_type: str,
        interval: str,
        side: str,
        status: str,
        quantity: Decimal,
        reference_price: Decimal,
        fill_price: Decimal,
        gross_notional: Decimal,
        fee_paid: Decimal,
        slippage_bps: Decimal,
        filled_at,
    ) -> PaperOrder:
        order = PaperOrder(
            signal_id=signal_id,
            instrument_id=instrument_id,
            strategy=strategy,
            market_type=market_type,
            interval=interval,
            side=side,
            status=status,
            quantity=quantity,
            reference_price=reference_price,
            fill_price=fill_price,
            gross_notional=gross_notional,
            fee_paid=fee_paid,
            slippage_bps=slippage_bps,
            filled_at=filled_at,
        )
        self.session.add(order)
        self.session.flush()
        return order

    def create_fill(
        self,
        *,
        order_id: int,
        instrument_id: int,
        side: str,
        quantity: Decimal,
        fill_price: Decimal,
        gross_notional: Decimal,
        fee_paid: Decimal,
        realized_pnl_delta: Decimal,
        filled_at,
    ) -> PaperFill:
        fill = PaperFill(
            order_id=order_id,
            instrument_id=instrument_id,
            side=side,
            quantity=quantity,
            fill_price=fill_price,
            gross_notional=gross_notional,
            fee_paid=fee_paid,
            realized_pnl_delta=realized_pnl_delta,
            filled_at=filled_at,
        )
        self.session.add(fill)
        self.session.flush()
        return fill

    def create_journal_entry(
        self,
        *,
        signal_id: int,
        order_id: int,
        fill_id: int,
        instrument_id: int,
        strategy: str,
        action: str,
        direction: str,
        quantity: Decimal,
        fill_price: Decimal,
        fee_paid: Decimal,
        realized_pnl_delta: Decimal,
        position_quantity_after: Decimal,
        event_time,
        metadata_json: dict[str, object],
    ) -> TradeJournalEntry:
        entry = TradeJournalEntry(
            signal_id=signal_id,
            order_id=order_id,
            fill_id=fill_id,
            instrument_id=instrument_id,
            strategy=strategy,
            action=action,
            direction=direction,
            quantity=quantity,
            fill_price=fill_price,
            fee_paid=fee_paid,
            realized_pnl_delta=realized_pnl_delta,
            position_quantity_after=position_quantity_after,
            event_time=event_time,
            metadata_json=metadata_json,
        )
        self.session.add(entry)
        self.session.flush()
        return entry

    def list_positions(self, *, strategy: str | None = None, symbol: str | None = None) -> list[tuple[PaperPosition, MarketInstrument]]:
        statement = select(PaperPosition, MarketInstrument).join(MarketInstrument, MarketInstrument.id == PaperPosition.instrument_id)
        if strategy is not None:
            statement = statement.where(PaperPosition.strategy == strategy)
        if symbol is not None:
            statement = statement.where(MarketInstrument.symbol == symbol.upper())
        statement = statement.order_by(MarketInstrument.symbol, PaperPosition.strategy)
        rows = self.session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]

    def list_journal_entries(self, limit: int = 100) -> list[tuple[TradeJournalEntry, MarketInstrument]]:
        statement = (
            select(TradeJournalEntry, MarketInstrument)
            .join(MarketInstrument, MarketInstrument.id == TradeJournalEntry.instrument_id)
            .order_by(desc(TradeJournalEntry.event_time), desc(TradeJournalEntry.id))
            .limit(limit)
        )
        rows = self.session.execute(statement).all()
        return [(row[0], row[1]) for row in rows]

    def get_trade_journal_totals_since(self, start_time) -> tuple[Decimal, Decimal]:
        statement = select(
            func.coalesce(func.sum(TradeJournalEntry.realized_pnl_delta), 0),
            func.coalesce(func.sum(TradeJournalEntry.fee_paid), 0),
        ).where(TradeJournalEntry.event_time >= start_time)
        realized_pnl, fees_paid = self.session.execute(statement).one()
        return Decimal(realized_pnl), Decimal(fees_paid)

    def get_latest_mark_price(self, instrument_id: int, interval: str) -> Decimal | None:
        statement = (
            select(FeatureSnapshot.close_price)
            .where(
                FeatureSnapshot.instrument_id == instrument_id,
                FeatureSnapshot.interval == interval,
            )
            .order_by(desc(FeatureSnapshot.as_of_time), desc(FeatureSnapshot.id))
            .limit(1)
        )
        return self.session.execute(statement).scalar_one_or_none()
