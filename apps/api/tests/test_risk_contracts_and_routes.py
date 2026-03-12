from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.risk import RiskEventResponse


EXPECTED_RISK_EVENT_FIELDS = {
    "signal_id",
    "strategy",
    "symbol",
    "market_type",
    "interval",
    "decision",
    "requested_notional_fraction",
    "approved_notional_fraction",
    "requested_quantity",
    "approved_quantity",
    "gross_exposure_after",
    "symbol_exposure_after",
    "strategy_exposure_after",
    "correlation_bucket",
    "correlation_exposure_after",
    "reasons",
    "metadata",
    "event_time",
}


def test_risk_event_schema_is_stable():
    assert set(RiskEventResponse.model_fields) == EXPECTED_RISK_EVENT_FIELDS
    assert set(RiskEventResponse.model_fields["reasons"].annotation.__args__[0].model_fields) == {
        "code",
        "message",
        "metric",
        "value",
        "threshold",
        "comparison",
    }


def test_risk_events_route_returns_typed_payload(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.risk.build_risk_events_response",
        lambda session, limit, decision: [
            RiskEventResponse(
                signal_id=42,
                strategy="spot_trend_rotation",
                symbol="BTCUSDT",
                market_type="spot",
                interval="1m",
                decision="rejected",
                requested_notional_fraction=Decimal("0.12"),
                approved_notional_fraction=Decimal("0"),
                requested_quantity=Decimal("12"),
                approved_quantity=Decimal("0"),
                gross_exposure_after=Decimal("0.15"),
                symbol_exposure_after=Decimal("0.20"),
                strategy_exposure_after=Decimal("0.10"),
                correlation_bucket="majors",
                correlation_exposure_after=Decimal("0.20"),
                reasons=[
                    {
                        "code": "per_symbol_cap",
                        "message": "Per-symbol exposure cap reduced the target size.",
                        "metric": "symbol_exposure_after",
                        "value": 0.25,
                        "threshold": 0.20,
                        "comparison": "<=",
                    }
                ],
                metadata={
                    "equity": "10000",
                    "feature_age_seconds": "12",
                },
                event_time=datetime(2026, 3, 13, 3, 0, tzinfo=timezone.utc),
            )
        ],
    )

    client = TestClient(create_app())
    response = client.get("/api/v1/risk/events?decision=rejected")

    assert response.status_code == 200
    payload = response.json()[0]
    assert payload["decision"] == "rejected"
    assert payload["reasons"][0]["code"] == "per_symbol_cap"
    assert payload["metadata"]["equity"] == "10000"
