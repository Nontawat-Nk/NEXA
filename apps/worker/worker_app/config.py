from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    api_base_url: str = "http://localhost:8000"
    worker_log_level: str = "INFO"
    data_provider_mode: str = "mock"


@lru_cache(maxsize=1)
def get_settings() -> WorkerSettings:
    return WorkerSettings()

