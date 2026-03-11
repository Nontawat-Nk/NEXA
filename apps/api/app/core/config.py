from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Crypto Intel API"
    api_v1_prefix: str = "/api/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    environment: str = "development"
    timezone: str = "UTC"
    cors_origins: List[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )

    database_url: str = "postgresql+psycopg://crypto:crypto@localhost:5432/crypto_intel"
    redis_url: str = "redis://localhost:6379/0"
    data_provider_mode: str = "mock"
    enable_docs: bool = True


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

