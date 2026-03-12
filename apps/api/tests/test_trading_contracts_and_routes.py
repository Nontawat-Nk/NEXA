from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.trading import PaperPositionResponse, PortfolioPnlResponse, StrategySignalResponse


EXPECTED_SIGNAL_FIELDS = {
    "strategy",
    "symbol",
    "direction",
    "confidence",
    "regime",
    "reasons",
    "entry",
    "stop",
    "targets",
    "rr",
    "sizing_hint",
    "market_type",
    "interval",
    "as_of_time",
    "signal_version",
}


def test_signal_payload_schema_is_stable():
    assert set(StrategySignalResponse.model_fields) == EXPECTED_SIGNAL_FIELDS
    assert set(StrategySignalResponse.model_fields["sizing_hint"].annotation.model_fields) == {
        "notional_fraction",
        "max_position_fraction",
        "risk_fraction",
    }
    assert set(StrategySignalResponse.model_fields["reasons"].annotation.__args__[0].model_fields) == {
        "code",
        "message",
        "metric",
        "value",
        "threshold",
        "comparison",
    }


def test_latest_signals_route_returns_typed_payload(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.signals.build_latest_signals_response",
        lambda session, limit, strategy, symbol: [
            StrategySignalResponse(
                strategy="spot_trend_rotation",
                symbol="BTCUSDT",
                direction="long",
                confidence=Decimal("0.82"),
                regime="trend_up",
                reasons=[
                    {
                        "code": "trend_strength",
                        "message": "20-bar trend gap is positive.",
                        "metric": "trend_sma_20_gap_bps",
                        "value": 150.0,
                        "threshold": 40.0,
                        "comparison": ">=",
                    }
                ],
                entry=Decimal("100"),
                stop=Decimal("97"),
                targets=[{"label": "t1", "price": Decimal("106")}],
                rr=Decimal("2"),
                sizing_hint={
                    "notional_fraction": Decimal("0.08"),
                    "max_position_fraction": Decimal("0.18"),
                    "risk_fraction": Decimal("0.01"),
                },
                market_type="spot",
                interval="1m",
                as_of_time=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
                signal_version="v1",
            )
        ],
    )

    client = TestClient(create_app())
    response = client.get("/api/v1/signals/latest")

    assert response.status_code == 200
    payload = response.json()[0]
    assert payload["strategy"] == "spot_trend_rotation"
    assert payload["symbol"] == "BTCUSDT"
    assert payload["reasons"][0]["code"] == "trend_strength"


def test_portfolio_routes_return_typed_payloads(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.portfolio.build_positions_response",
        lambda session, strategy, symbol: [
            PaperPositionResponse(
                strategy="futures_momentum_orderflow",
                market_type="futures",
                symbol="BTCUSDT",
                interval="1m",
                quantity=Decimal("10"),
                average_entry_price=Decimal("100"),
                mark_price=Decimal("105"),
                realized_pnl=Decimal("0"),
                unrealized_pnl=Decimal("50"),
                fees_paid=Decimal("1"),
                net_pnl=Decimal("49"),
                last_fill_price=Decimal("100"),
                last_fill_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
            )
        ],
    )
    monkeypatch.setattr(
        "app.api.routes.portfolio.build_portfolio_pnl_response",
        lambda session, settings: PortfolioPnlResponse(
            initial_capital=Decimal("10000"),
            realized_pnl=Decimal("50"),
            unrealized_pnl=Decimal("25"),
            fees_paid=Decimal("2"),
            net_pnl=Decimal("73"),
            equity=Decimal("10073"),
            open_positions=1,
        ),
    )

    client = TestClient(create_app())
    positions_response = client.get("/api/v1/portfolio/positions")
    pnl_response = client.get("/api/v1/portfolio/pnl")

    assert positions_response.status_code == 200
    assert pnl_response.status_code == 200
    assert positions_response.json()[0]["symbol"] == "BTCUSDT"
    assert pnl_response.json()["equity"] == "10073"
