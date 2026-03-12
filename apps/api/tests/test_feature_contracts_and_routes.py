from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.features.definitions import FEATURE_NAME_SET
from app.main import create_app
from app.schemas.features import FeatureSnapshotResponse


FEATURE_META_FIELDS = {
    "symbol",
    "interval",
    "feature_version",
    "as_of_time",
    "source_bar_open_time",
    "source_bar_close_time",
    "close_price",
    "input_bar_count",
    "input_trade_count",
    "input_orderbook_levels",
}


def test_feature_names_are_stable_and_aligned_with_response_schema():
    schema_fields = set(FeatureSnapshotResponse.model_fields)
    assert FEATURE_NAME_SET == schema_fields.difference(FEATURE_META_FIELDS)


def test_latest_feature_route_returns_typed_payload(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.features.build_latest_feature_response",
        lambda session, symbol, interval: FeatureSnapshotResponse(
            symbol=symbol.upper(),
            interval=interval,
            feature_version="v1",
            as_of_time=datetime(2026, 3, 12, 1, 0, tzinfo=timezone.utc),
            source_bar_open_time=datetime(2026, 3, 12, 0, 59, tzinfo=timezone.utc),
            source_bar_close_time=datetime(2026, 3, 12, 1, 0, tzinfo=timezone.utc),
            close_price=100.0,
            trend_sma_20_gap_bps=10.0,
            trend_sma_50_gap_bps=12.0,
            trend_ema_21_slope_bps=5.0,
            momentum_return_1_bps=2.0,
            momentum_return_5_bps=8.0,
            momentum_return_20_bps=20.0,
            momentum_rsi_14=60.0,
            volatility_realized_20=0.02,
            volatility_atr_14_bps=55.0,
            volatility_range_20_bps=120.0,
            micro_spread_bps=3.0,
            micro_orderbook_imbalance_top5=0.1,
            micro_trade_imbalance_50=0.08,
            derivatives_funding_rate=0.0002,
            derivatives_open_interest_change_1_pct=1.0,
            derivatives_open_interest_value=123456.0,
            flow_taker_buy_ratio_20=0.55,
            input_bar_count=60,
            input_trade_count=50,
            input_orderbook_levels=10,
        ),
    )

    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/features/BTCUSDT/latest?interval=1m")

    assert response.status_code == 200
    payload = response.json()
    assert payload["symbol"] == "BTCUSDT"
    assert payload["trend_sma_20_gap_bps"] == 10.0
    assert "flow_taker_buy_ratio_20" in payload


def test_latest_regime_route_returns_typed_payload(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.regime.build_latest_regime_response",
        lambda session, interval: {
            "interval": interval,
            "feature_version": "v1",
            "as_of_time": datetime(2026, 3, 12, 1, 0, tzinfo=timezone.utc),
            "regime": "trend_up",
            "confidence": 0.82,
            "trend_score": 0.78,
            "momentum_score": 0.74,
            "volatility_score": 0.31,
            "breadth_score": 0.66,
            "leverage_score": 0.55,
            "liquidity_score": 0.70,
            "instrument_count": 2,
            "leader_symbol": "BTCUSDT",
            "reason_bundle": [
                {
                    "key": "trend_score",
                    "value": 0.78,
                    "threshold": 0.70,
                    "comparison": ">=",
                    "message": "BTC trend score is 0.780.",
                }
            ],
        },
    )

    app = create_app()
    client = TestClient(app)
    response = client.get("/api/v1/regime/latest?interval=1m")

    assert response.status_code == 200
    payload = response.json()
    assert payload["regime"] == "trend_up"
    assert payload["reason_bundle"][0]["key"] == "trend_score"
