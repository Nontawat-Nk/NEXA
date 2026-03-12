from datetime import datetime, timezone
from decimal import Decimal

from app.arbitrage.math import fee_adjusted_spread_bps, funding_edge_bps
from app.arbitrage.ranking import rank_opportunities
from app.arbitrage.types import ArbitrageOpportunityCandidate


def make_candidate(*, key: str, net_edge: str, gross_edge: str, feasible: bool, timestamp_minute: int) -> ArbitrageOpportunityCandidate:
    return ArbitrageOpportunityCandidate(
        opportunity_key=key,
        opportunity_type="cross_exchange_spread",
        symbol="BTCUSDT",
        path="A->B",
        direction="buy_low_sell_high",
        primary_exchange="A",
        secondary_exchange="B",
        execution_mode="paper",
        feasible=feasible,
        as_of_time=datetime(2026, 3, 13, 0, timestamp_minute, tzinfo=timezone.utc),
        gross_edge_bps=Decimal(gross_edge),
        net_edge_bps=Decimal(net_edge),
        fee_bps=Decimal("4"),
        slippage_bps=Decimal("2"),
        funding_edge_bps=Decimal("0"),
        estimated_profit_quote=Decimal("1"),
        reference_notional=Decimal("10000"),
    )


def test_fee_adjusted_spread_math_is_fee_and_slippage_aware():
    gross_edge_bps, net_edge_bps = fee_adjusted_spread_bps(
        buy_price=Decimal("100"),
        sell_price=Decimal("101"),
        fee_bps=Decimal("6"),
        slippage_bps=Decimal("4"),
    )

    assert gross_edge_bps == Decimal("100.00000000")
    assert net_edge_bps == Decimal("90.00000000")
    assert funding_edge_bps(funding_rate=Decimal("0.0005"), horizon_hours=Decimal("8")) == Decimal("5.00000000")


def test_opportunity_ranking_is_deterministic():
    unordered = [
        make_candidate(key="gamma", net_edge="12", gross_edge="18", feasible=False, timestamp_minute=3),
        make_candidate(key="beta", net_edge="25", gross_edge="30", feasible=True, timestamp_minute=2),
        make_candidate(key="alpha", net_edge="25", gross_edge="30", feasible=True, timestamp_minute=1),
    ]

    ranked = rank_opportunities(unordered)

    assert [item.opportunity_key for item in ranked] == ["alpha", "beta", "gamma"]
    assert [item.rank for item in ranked] == [1, 2, 3]
