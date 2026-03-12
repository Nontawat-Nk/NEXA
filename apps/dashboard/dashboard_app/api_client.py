from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from dashboard_app.config import DashboardSettings


class DashboardApiError(RuntimeError):
    pass


@dataclass
class DashboardApiClient:
    settings: DashboardSettings

    def __post_init__(self) -> None:
        self._client = httpx.Client(
            base_url=self.settings.dashboard_api_base_url,
            timeout=self.settings.dashboard_request_timeout_seconds,
        )

    def get_health(self) -> dict[str, Any] | None:
        return self._get_json("/health", default=None)

    def get_status(self) -> dict[str, Any] | None:
        return self._get_json("/status", default=None)

    def get_regime(self, interval: str) -> dict[str, Any] | None:
        return self._get_json("/api/v1/regime/latest", params={"interval": interval}, default=None)

    def get_feature(self, symbol: str, interval: str) -> dict[str, Any] | None:
        return self._get_json(f"/api/v1/features/{symbol}/latest", params={"interval": interval}, default=None, allow_404=True)

    def list_signals(self, *, limit: int = 50, strategy: str | None = None, symbol: str | None = None) -> list[dict[str, Any]]:
        params = {"limit": limit}
        if strategy:
            params["strategy"] = strategy
        if symbol:
            params["symbol"] = symbol
        return self._get_json("/api/v1/signals/latest", params=params, default=[])

    def list_arbitrage(self) -> list[dict[str, Any]]:
        return self._get_json("/api/v1/arbitrage/opportunities", default=[])

    def list_positions(self) -> list[dict[str, Any]]:
        return self._get_json("/api/v1/portfolio/positions", default=[])

    def get_portfolio_pnl(self) -> dict[str, Any] | None:
        return self._get_json("/api/v1/portfolio/pnl", default=None)

    def list_trade_journal(self, *, limit: int = 100) -> list[dict[str, Any]]:
        return self._get_json("/api/v1/portfolio/journal", params={"limit": limit}, default=[])

    def list_risk_events(self, *, limit: int = 100, decision: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"limit": limit}
        if decision:
            params["decision"] = decision
        return self._get_json("/api/v1/risk/events", params=params, default=[])

    def list_backtest_runs(self) -> list[dict[str, Any]]:
        return self._get_json("/api/v1/backtests/runs", default=[], allow_404=True)

    def get_backtest_run(self, run_name: str) -> dict[str, Any] | None:
        return self._get_json(f"/api/v1/backtests/runs/{run_name}", default=None, allow_404=True)

    def get_model_summary(self, artifact_name: str, model_name: str | None = None) -> dict[str, Any] | None:
        if not artifact_name:
            return None
        params: dict[str, Any] = {}
        if model_name:
            params["model_name"] = model_name
        return self._get_json(f"/api/v1/predictions/artifacts/{artifact_name}", params=params, default=None, allow_404=True)

    def list_predictions(
        self,
        *,
        artifact_name: str,
        model_name: str | None = None,
        limit: int = 50,
        strategy: str | None = None,
        symbol: str | None = None,
    ) -> list[dict[str, Any]]:
        if not artifact_name:
            return []
        params: dict[str, Any] = {"artifact_name": artifact_name, "limit": limit}
        if model_name:
            params["model_name"] = model_name
        if strategy:
            params["strategy"] = strategy
        if symbol:
            params["symbol"] = symbol
        return self._get_json("/api/v1/predictions/latest", params=params, default=[], allow_404=True)

    def close(self) -> None:
        self._client.close()

    def _get_json(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        default,
        allow_404: bool = False,
    ):
        try:
            response = self._client.get(path, params=params)
            if allow_404 and response.status_code == 404:
                return default
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            raise DashboardApiError(f"{path} failed with status {exc.response.status_code}: {exc.response.text}") from exc
        except httpx.HTTPError as exc:
            raise DashboardApiError(f"{path} request failed: {exc}") from exc
