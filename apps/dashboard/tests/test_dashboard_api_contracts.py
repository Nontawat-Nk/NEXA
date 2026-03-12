from __future__ import annotations

from app.main import create_app


EXPECTED_DASHBOARD_API_PATHS = {
    "/health",
    "/status",
    "/api/v1/regime/latest",
    "/api/v1/features/{symbol}/latest",
    "/api/v1/signals/latest",
    "/api/v1/arbitrage/opportunities",
    "/api/v1/portfolio/pnl",
    "/api/v1/portfolio/positions",
    "/api/v1/portfolio/journal",
    "/api/v1/risk/events",
    "/api/v1/backtests/runs",
    "/api/v1/backtests/runs/{run_name}",
    "/api/v1/predictions/latest",
    "/api/v1/predictions/artifacts/{artifact_name}",
}


def test_dashboard_expected_api_contracts_exist():
    app = create_app()
    route_paths = {route.path for route in app.routes}

    missing = EXPECTED_DASHBOARD_API_PATHS - route_paths
    assert not missing
