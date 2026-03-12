from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.arbitrage import ArbitrageOpportunityResponse


EXPECTED_ARBITRAGE_FIELDS = {
    "key",
    "opportunity_type",
    "symbol",
    "path",
    "direction",
    "primary_exchange",
    "secondary_exchange",
    "execution_mode",
    "feasible",
    "rank",
    "as_of_time",
    "evaluated_at",
    "gross_edge_bps",
    "net_edge_bps",
    "fee_bps",
    "slippage_bps",
    "funding_edge_bps",
    "estimated_profit_quote",
    "reference_notional",
    "reasons",
    "legs",
    "metadata",
}


def test_arbitrage_response_schema_is_stable():
    assert set(ArbitrageOpportunityResponse.model_fields) == EXPECTED_ARBITRAGE_FIELDS
    assert set(ArbitrageOpportunityResponse.model_fields["reasons"].annotation.__args__[0].model_fields) == {
        "code",
        "message",
        "metric",
        "value",
        "threshold",
        "comparison",
    }
    assert set(ArbitrageOpportunityResponse.model_fields["legs"].annotation.__args__[0].model_fields) == {
        "exchange",
        "symbol",
        "market_type",
        "side",
        "reference_price",
        "fee_bps",
        "slippage_bps",
        "role",
    }


def test_ranked_arbitrage_route_returns_typed_payload(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.arbitrage.build_ranked_arbitrage_response",
        lambda session, settings, limit, feasible_only, refresh: [
            ArbitrageOpportunityResponse(
                key="cross-exchange:spot:BTCUSDT:A:B",
                opportunity_type="cross_exchange_spread",
                symbol="BTCUSDT",
                path="A->B",
                direction="buy_low_sell_high",
                primary_exchange="A",
                secondary_exchange="B",
                execution_mode="paper",
                feasible=True,
                rank=1,
                as_of_time=datetime(2026, 3, 13, 4, 0, tzinfo=timezone.utc),
                evaluated_at=datetime(2026, 3, 13, 4, 0, tzinfo=timezone.utc),
                gross_edge_bps=Decimal("25"),
                net_edge_bps=Decimal("14"),
                fee_bps=Decimal("6"),
                slippage_bps=Decimal("5"),
                funding_edge_bps=Decimal("0"),
                estimated_profit_quote=Decimal("14"),
                reference_notional=Decimal("10000"),
                reasons=[],
                legs=[
                    {
                        "exchange": "A",
                        "symbol": "BTCUSDT",
                        "market_type": "spot",
                        "side": "buy",
                        "reference_price": Decimal("100"),
                        "fee_bps": Decimal("3"),
                        "slippage_bps": Decimal("2.5"),
                        "role": "entry",
                    }
                ],
                metadata={"base_asset": "BTC", "quote_asset": "USDT"},
            )
        ],
    )

    client = TestClient(create_app())
    response = client.get("/api/v1/arbitrage/opportunities?refresh=false")

    assert response.status_code == 200
    payload = response.json()[0]
    assert payload["key"] == "cross-exchange:spot:BTCUSDT:A:B"
    assert payload["legs"][0]["exchange"] == "A"
    assert payload["net_edge_bps"] == "14"
