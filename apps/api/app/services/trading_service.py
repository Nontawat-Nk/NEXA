from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.repositories.paper_trading import PaperTradingRepository
from app.db.repositories.strategy_signals import StrategySignalRepository
from app.schemas.trading import (
    PaperPositionResponse,
    PortfolioPnlResponse,
    SignalReasonResponse,
    SignalTargetResponse,
    SizingHintResponse,
    StrategySignalResponse,
    TradeJournalEntryResponse,
)
from app.trading.engine import StrategyEngine
from app.trading.helpers import signed_unrealized_pnl
from app.trading.paper_broker import PaperBroker
from app.trading.types import StrategyName


def run_strategy_cycle(session: Session, settings: Settings, *, interval: str, symbols: list[str] | None = None):
    engine = StrategyEngine(
        signal_repository=StrategySignalRepository(session),
        paper_repository=PaperTradingRepository(session),
        settings=settings,
    )
    return engine.run(interval=interval, symbols=symbols, execute_paper=True)


def build_latest_signals_response(
    session: Session,
    *,
    limit: int = 50,
    strategy: StrategyName | None = None,
    symbol: str | None = None,
) -> list[StrategySignalResponse]:
    repository = StrategySignalRepository(session)
    rows = repository.list_latest_signals(limit=limit, strategy=strategy, symbol=symbol)
    return [
        StrategySignalResponse(
            strategy=signal.strategy,
            symbol=instrument.symbol,
            direction=signal.direction,
            confidence=signal.confidence,
            regime=signal.regime,
            reasons=[
                SignalReasonResponse(
                    code=reason["code"],
                    message=reason["message"],
                    metric=reason["metric"],
                    value=float(reason["value"]),
                    threshold=float(reason["threshold"]),
                    comparison=reason["comparison"],
                )
                for reason in signal.reasons
            ],
            entry=signal.entry_price,
            stop=signal.stop_price,
            targets=[
                SignalTargetResponse(
                    label=target["label"],
                    price=Decimal(target["price"]),
                )
                for target in signal.targets
            ],
            rr=signal.risk_reward_ratio,
            sizing_hint=SizingHintResponse(
                notional_fraction=Decimal(signal.sizing_hint["notional_fraction"]),
                max_position_fraction=Decimal(signal.sizing_hint["max_position_fraction"]),
                risk_fraction=Decimal(signal.sizing_hint["risk_fraction"]),
            ),
            market_type=signal.market_type,
            interval=signal.interval,
            as_of_time=signal.as_of_time,
            signal_version=signal.signal_version,
        )
        for signal, instrument in rows
    ]


def build_positions_response(
    session: Session,
    *,
    strategy: str | None = None,
    symbol: str | None = None,
) -> list[PaperPositionResponse]:
    repository = PaperTradingRepository(session)
    rows = repository.list_positions(strategy=strategy, symbol=symbol)
    responses: list[PaperPositionResponse] = []
    for position, instrument in rows:
        mark_price = repository.get_latest_mark_price(position.instrument_id, position.interval) or position.average_entry_price or Decimal("0")
        unrealized = signed_unrealized_pnl(position.quantity, position.average_entry_price, mark_price)
        net_pnl = position.realized_pnl + unrealized - position.fees_paid
        responses.append(
            PaperPositionResponse(
                strategy=position.strategy,
                market_type=position.market_type,
                symbol=instrument.symbol,
                interval=position.interval,
                quantity=position.quantity,
                average_entry_price=position.average_entry_price,
                mark_price=mark_price,
                realized_pnl=position.realized_pnl,
                unrealized_pnl=unrealized,
                fees_paid=position.fees_paid,
                net_pnl=net_pnl,
                last_fill_price=position.last_fill_price,
                last_fill_at=position.last_fill_at,
            )
        )
    return responses


def build_portfolio_pnl_response(session: Session, settings: Settings) -> PortfolioPnlResponse:
    broker = PaperBroker(PaperTradingRepository(session), settings)
    summary = broker.portfolio_summary()
    return PortfolioPnlResponse(
        initial_capital=summary.initial_capital,
        realized_pnl=summary.realized_pnl,
        unrealized_pnl=summary.unrealized_pnl,
        fees_paid=summary.fees_paid,
        net_pnl=summary.realized_pnl + summary.unrealized_pnl - summary.fees_paid,
        equity=summary.equity,
        open_positions=summary.open_positions,
    )


def build_trade_journal_response(session: Session, *, limit: int = 100) -> list[TradeJournalEntryResponse]:
    repository = PaperTradingRepository(session)
    rows = repository.list_journal_entries(limit=limit)
    return [
        TradeJournalEntryResponse(
            signal_id=entry.signal_id,
            order_id=entry.order_id,
            fill_id=entry.fill_id,
            strategy=entry.strategy,
            symbol=instrument.symbol,
            action=entry.action,
            direction=entry.direction,
            quantity=entry.quantity,
            fill_price=entry.fill_price,
            fee_paid=entry.fee_paid,
            realized_pnl_delta=entry.realized_pnl_delta,
            position_quantity_after=entry.position_quantity_after,
            event_time=entry.event_time,
            metadata={key: str(value) for key, value in entry.metadata_json.items()},
        )
        for entry, instrument in rows
    ]
