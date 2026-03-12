from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.ml import ModelSummaryResponse, StrategyPredictionResponse


def test_prediction_payload_schema_is_stable():
    assert set(StrategyPredictionResponse.model_fields) == {
        "artifact_name",
        "model_name",
        "signal_id",
        "strategy",
        "symbol",
        "market_type",
        "interval",
        "direction",
        "regime",
        "as_of_time",
        "probability",
        "threshold",
        "filter_passed",
    }


def test_prediction_routes_return_typed_payloads(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.predictions.build_latest_predictions_response",
        lambda session, settings, artifact_name, model_name, limit, strategy, symbol: [
            StrategyPredictionResponse(
                artifact_name="sample",
                model_name="logistic_regression",
                signal_id=1,
                strategy="spot_trend_rotation",
                symbol="BTCUSDT",
                market_type="spot",
                interval="1m",
                direction="long",
                regime="trend_up",
                as_of_time=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
                probability=0.82,
                threshold=0.55,
                filter_passed=True,
            )
        ],
    )
    monkeypatch.setattr(
        "app.api.routes.predictions.build_model_summary_response",
        lambda session, settings, artifact_name, model_name: ModelSummaryResponse(
            artifact_name="sample",
            run_name="sample",
            trained_at=datetime(2026, 3, 13, 1, 0, tzinfo=timezone.utc),
            default_model_name="logistic_regression",
            model_name="logistic_regression",
            model_kind="logistic_regression",
            threshold=0.55,
            feature_names=["f1", "f2"],
            label_horizon_bars=1,
            positive_return_threshold_bps=0.0,
            train_metrics={
                "samples": 10,
                "positives": 5,
                "positive_rate": 0.5,
                "accuracy": 0.8,
                "precision": 0.75,
                "recall": 0.8,
                "f1": 0.775,
                "log_loss": 0.5,
                "brier_score": 0.2,
                "average_target_return_bps": 10.0,
            },
            validation_metrics={
                "samples": 4,
                "positives": 2,
                "positive_rate": 0.5,
                "accuracy": 0.75,
                "precision": 0.67,
                "recall": 1.0,
                "f1": 0.8,
                "log_loss": 0.55,
                "brier_score": 0.21,
                "average_target_return_bps": 12.0,
            },
            test_metrics={
                "samples": 4,
                "positives": 2,
                "positive_rate": 0.5,
                "accuracy": 0.75,
                "precision": 0.67,
                "recall": 1.0,
                "f1": 0.8,
                "log_loss": 0.55,
                "brier_score": 0.21,
                "average_target_return_bps": 12.0,
            },
            walk_forward=[],
            feature_importances=[{"name": "f1", "importance": 1.0}],
        ),
    )

    client = TestClient(create_app())
    predictions_response = client.get("/api/v1/predictions/latest", params={"artifact_name": "sample"})
    summary_response = client.get("/api/v1/predictions/artifacts/sample")

    assert predictions_response.status_code == 200
    assert summary_response.status_code == 200
    assert predictions_response.json()[0]["symbol"] == "BTCUSDT"
    assert summary_response.json()["model_name"] == "logistic_regression"
