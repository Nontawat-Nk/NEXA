from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_ok():
    app = create_app()
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "api"
    assert payload["trading_mode"] == "paper"


def test_status_endpoint_returns_database_snapshot(monkeypatch):
    from app.db.session import DatabaseStatusSnapshot

    monkeypatch.setattr(
        "app.services.status_service.get_database_status",
        lambda: DatabaseStatusSnapshot(
            reachable=True,
            latency_ms=3.21,
            migration_revision="0001_create_service_runtime_state",
        ),
    )

    class DummySession:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr("app.services.status_service.db_session_context", lambda: DummySession())
    monkeypatch.setattr(
        "app.services.status_service.get_runtime_state",
        lambda session, service_name: type(
            "RuntimeState",
            (),
            {
                "service_name": "api",
                "status": "running",
                "process_started_at": datetime(2026, 3, 12, 0, 0, tzinfo=timezone.utc),
                "last_seen_at": datetime(2026, 3, 12, 0, 0, 30, tzinfo=timezone.utc),
            },
        )(),
    )

    app = create_app()
    client = TestClient(app)

    response = client.get("/status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"]["reachable"] is True
    assert payload["database"]["migration_revision"] == "0001_create_service_runtime_state"
