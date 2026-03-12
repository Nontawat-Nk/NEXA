from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

from app.core.config import Settings
from app.risk.engine import RiskEngine
from app.risk.types import RiskDecisionStatus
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
    def __init__(
        self,
        *,
        positions: list[tuple[FakePosition, object]] | None = None,
        marks: dict[tuple[int, str], Decimal] | None = None,
        daily_realized_pnl: Decimal = Decimal("0"),
        daily_fees: Decimal = Decimal("0"),
    ) -> None:
        self.positions = positions or []
        self.marks = marks or {}
        self.daily_realized_pnl = daily_realized_pnl
        self.daily_fees = daily_fees

    def get_position(self, *, strategy: str, instrument_id: int, interval: str):
        for position, _instrument in self.positions:
            if position.strategy == strategy and position.instrument_id == instrument_id and position.interval == interval:
                return position
        return None

    def list_positions(self, *, strategy=None, symbol=None):
        rows = self.positions
        if strategy is not None:
            rows = [row for row in rows if row[0].strategy == strategy]
        if symbol is not None:
            rows = [row for row in rows if row[1].symbol == symbol]
        return rows

    def get_latest_mark_price(self, instrument_id: int, interval: str):
        return self.marks.get((instrument_id, interval))

    def get_trade_journal_totals_since(self, start_time):
        return self.daily_realized_pnl, self.daily_fees


def make_signal(
    *,
    signal_id: int = 1,
    strategy: StrategyName = StrategyName.SPOT_TREND_ROTATION,
    symbol: str = "BTCUSDT",
    instrument_id: int = 1,
    market_type: MarketType = MarketType.SPOT,
    as_of_time: datetime | None = None,
    entry: str = "100",
    stop: str = "95",
    notional_fraction: str = "0.10",
) -> PersistedStrategySignal:
    payload = StrategySignalPayload(
        strategy=strategy,
        market_type=market_type,
        symbol=symbol,
        interval="1m",
        as_of_time=as_of_time or datetime.now(timezone.utc),
        direction=SignalDirection.LONG,
        confidence=Decimal("0.80"),
        regime="trend_up",
        reasons=[
            SignalReason(
                code="deterministic",
                message="deterministic test signal",
                metric="trend_sma_20_gap_bps",
                value=120.0,
                threshold=50.0,
                comparison=">=",
            )
        ],
        entry=Decimal(entry),
        stop=Decimal(stop),
        targets=[SignalTarget(label="t1", price=Decimal("110"))],
        rr=Decimal("2"),
        sizing_hint=SizingHint(
            notional_fraction=Decimal(notional_fraction),
            max_position_fraction=Decimal("0.50"),
            risk_fraction=Decimal("0.01"),
        ),
        signal_version="v1",
    )
    return PersistedStrategySignal(id=signal_id, instrument_id=instrument_id, payload=payload)


def test_stale_market_data_is_rejected():
    repository = FakePaperTradingRepository()
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        risk_stale_data_seconds=60,
    )
    engine = RiskEngine(repository, settings)

    signal = make_signal(as_of_time=datetime.now(timezone.utc) - timedelta(minutes=10))
    decision = engine.evaluate(signal)

    assert decision.status is RiskDecisionStatus.REJECTED
    assert [reason.code for reason in decision.reasons] == ["stale_market_data"]


def test_per_trade_risk_limit_resizes_requested_fraction():
    repository = FakePaperTradingRepository()
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        risk_max_trade_risk_fraction=Decimal("0.01"),
        risk_budget_spot_trend_rotation_fraction=Decimal("0.50"),
        risk_per_symbol_cap_fraction=Decimal("0.50"),
        risk_correlated_bucket_cap_fraction=Decimal("0.50"),
        risk_stale_data_seconds=600,
        risk_max_estimated_slippage_bps=Decimal("50"),
    )
    engine = RiskEngine(repository, settings)

    signal = make_signal(notional_fraction="0.40", entry="100", stop="95")
    decision = engine.evaluate(signal)

    assert decision.status is RiskDecisionStatus.RESIZED
    assert decision.approved_notional_fraction == Decimal("0.20000000")
    assert "per_trade_risk_limit" in [reason.code for reason in decision.reasons]


def test_daily_loss_guard_rejects_new_risk():
    repository = FakePaperTradingRepository(
        daily_realized_pnl=Decimal("-350"),
        daily_fees=Decimal("0"),
    )
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        risk_daily_loss_limit_fraction=Decimal("0.03"),
        risk_stale_data_seconds=600,
        risk_max_estimated_slippage_bps=Decimal("50"),
    )
    engine = RiskEngine(repository, settings)

    decision = engine.evaluate(make_signal())

    assert decision.status is RiskDecisionStatus.REJECTED
    assert "daily_loss_guard" in [reason.code for reason in decision.reasons]


def test_per_symbol_cap_can_reject_trade():
    existing_position = FakePosition(
        strategy=StrategyName.FUTURES_MOMENTUM_ORDERFLOW.value,
        market_type=MarketType.FUTURES.value,
        instrument_id=2,
        interval="1m",
        quantity=Decimal("20"),
        average_entry_price=Decimal("100"),
        realized_pnl=Decimal("0"),
        fees_paid=Decimal("0"),
        last_fill_price=Decimal("100"),
        last_fill_at=datetime.now(timezone.utc),
    )
    repository = FakePaperTradingRepository(
        positions=[(existing_position, SimpleNamespace(symbol="BTCUSDT"))],
        marks={(2, "1m"): Decimal("100")},
    )
    settings = Settings(
        paper_initial_capital=Decimal("10000"),
        risk_per_symbol_cap_fraction=Decimal("0.20"),
        risk_stale_data_seconds=600,
        risk_max_estimated_slippage_bps=Decimal("50"),
    )
    engine = RiskEngine(repository, settings)

    decision = engine.evaluate(make_signal(instrument_id=1, notional_fraction="0.05"))

    assert decision.status is RiskDecisionStatus.REJECTED
    assert decision.approved_notional_fraction == Decimal("0")
    assert "per_symbol_cap" in [reason.code for reason in decision.reasons]
