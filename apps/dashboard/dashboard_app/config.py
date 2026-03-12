from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


DASHBOARD_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[3]


class DashboardSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(DASHBOARD_DIR / ".env"), str(REPO_ROOT / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    dashboard_title: str = "NEXA Operations Dashboard"
    dashboard_api_base_url: str = "http://localhost:8000"
    dashboard_request_timeout_seconds: float = 10.0
    dashboard_default_symbol: str = "BTCUSDT"
    dashboard_default_interval: str = "1m"
    dashboard_default_ml_artifact: str = ""
    dashboard_port: int = 8501


@lru_cache(maxsize=1)
def get_settings() -> DashboardSettings:
    return DashboardSettings()
