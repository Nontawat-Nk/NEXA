from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.core.config import Settings
from app.trading.paper_broker import PaperBroker
from app.trading.types import (
    MarketType,
    PersistedStrategySignal,
    SignalDirection,
    SignalReason,
    SignalTarget,
    SizingHint,
    StrategyName,
    StrategySignalPayload,
)


@dataclass
class FakePosition:
    strategy: str
    market_type: str
    instrument_id: int
    interval: str
    quantity: Decimal
    average_entry_price: Decimal | None
    realized_pnl: Decimal
    fees_paid: Decimal
    last_fill_price: Decimal | None
    last_fill_at: datetime | None


class FakePaperTradingRepository:
    def __init__(self, mark_price: Decimal) -> None:
        self.mark_price = mark_price
        self._signal_orders: set[int] = set()
        self.position: FakePosition | None = None
        self.orders = []
        self.fills = []
        self.journal = []

    def signal_has_order(self, signal_id: int) -> bool:
        return signal_id in self._signal_orders

    def get_position(self, *, strategy: str, instrument_id: int, interval: str):
        return self.position

    def create_order(self, **kwargs):
        order = SimpleNamespace(id=len(self.orders) + 1, **kwargs)
        self.orders.append(order)
        self._signal_orders.add(kwargs["signal_id"])
        return order

    def create_fill(self, **kwargs):
        fill = SimpleNamespace(id=len(self.fills) + 1, **kwargs)
        self.fills.append(fill)
        return fill

    def save_position(self, **kwargs):
        self.position = FakePosition(**kwargs)
        return self.position

    def create_journal_entry(self, **kwargs):
        self.journal.append(SimpleNamespace(id=len(self.journal) + 1, **kwargs))
        return self.journal[-1]

    def list_positions(self, *, strategy=None, symbol=None):
        if self.position is None:
            return []
        return [(self.position, SimpleNamespace(symbol="BTCUSDT"))]

    def get_latest_mark_price(self, instrument_id: int, interval: str):
        return self.mark_price


def make_signal(signal_id: int, *, entry: str, direction: SignalDirection, notional_fraction: str) -> PersistedStrategySignal:
    payload = StrategySignalPayload(
        strategy=StrategyName.FUTURES_MOMENTUM_ORDERFLOW,
        market_type=MarketType.FUTURES,
        symbol="BTCUSDT",
        interval="1m",
        as_of_time=datetime(2026, 3, 13, signal_id, 0, tzinfo=timezone.utc),
        direction=direction,
        confidence=Decimal("0.8"),
        regime="trend_up",
        reasons=[
            SignalReason(
                code="test",
                message="deterministic test signal",
                metric="momentum_return_5_bps",
                value=100.0,
                threshold=80.0,
                comparison=">=",
            )
        ],
        entry=Decimal(entry),
        stop=Decimal("95"),
        targets=[SignalTarget(label="t1", price=Decimal("110"))],
        rr=Decimal("2"),
        sizing_hint=SizingHint(
            notional_fraction=Decimal(notional_fraction),
            max_position_fraction=Decimal("0.2"),
            risk_fraction=Decimal("0.01"),
        ),
        signal_version="v1",
    )
    return PersistedStrategySignal(id=signal_id, instrument_id=1, payload=payload)


def test_paper_broker_simulates_fill_and_updates_pnl():
    repository = FakePaperTradingRepository(mark_price=Decimal("105"))
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        paper_futures_fee_bps=Decimal("10"),
        paper_futures_slippage_bps=Decimal("0"),
    )
    broker = PaperBroker(repository, settings)

    broker.execute_signal(make_signal(1, entry="100", direction=SignalDirection.LONG, notional_fraction="0.1"))
    summary_after_open = broker.portfolio_summary()

    assert len(repository.orders) == 1
    assert repository.position is not None
    assert repository.position.quantity == Decimal("10.00000000")
    assert summary_after_open.unrealized_pnl == Decimal("50.000000000000000000")
    assert summary_after_open.open_positions == 1

    repository.mark_price = Decimal("105")
    broker.execute_signal(make_signal(2, entry="105", direction=SignalDirection.SHORT, notional_fraction="0"))
    summary_after_close = broker.portfolio_summary()

    assert len(repository.fills) == 2
    assert repository.position is not None
    assert repository.position.quantity == Decimal("0")
    assert repository.position.realized_pnl == Decimal("50.000000000000000000")
    assert summary_after_close.realized_pnl == Decimal("50.000000000000000000")
    assert summary_after_close.open_positions == 0
    assert summary_after_close.fees_paid > Decimal("0")


def test_paper_broker_skips_duplicate_signal_execution():
    repository = FakePaperTradingRepository(mark_price=Decimal("100"))
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        paper_futures_fee_bps=Decimal("0"),
        paper_futures_slippage_bps=Decimal("0"),
    )
    broker = PaperBroker(repository, settings)
    signal = make_signal(7, entry="100", direction=SignalDirection.LONG, notional_fraction="0.1")

    first = broker.execute_signal(signal)
    second = broker.execute_signal(signal)

    assert first is not None
    assert second is None
    assert len(repository.orders) == 1
