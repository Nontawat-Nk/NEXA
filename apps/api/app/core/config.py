from __future__ import annotations

from enum import Enum
from functools import lru_cache
from pathlib import Path
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


API_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = Path(__file__).resolve().parents[4]


class Environment(str, Enum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class TradingMode(str, Enum):
    PAPER = "paper"
    LIVE = "live"


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(API_DIR / ".env"), str(REPO_ROOT / ".env")),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "NEXA API"
    app_version: str = "0.1.0"
    service_name: str = "api"
    api_v1_prefix: str = "/api/v1"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    environment: Environment = Environment.DEVELOPMENT
    timezone: Literal["UTC"] = "UTC"
    log_level: LogLevel = LogLevel.INFO
    enable_docs: bool = True
    trading_mode: TradingMode = TradingMode.PAPER
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    )
    database_url: str = "postgresql+psycopg://nexa:nexa@localhost:5432/nexa"
    sqlalchemy_echo: bool = False
    redis_url: str = "redis://localhost:6379/0"
    market_data_exchange_code: str = "BINANCE_FUTURES"
    market_data_exchange_name: str = "Binance USD-M Futures"
    market_data_symbols: list[str] = Field(default_factory=lambda: ["BTCUSDT", "ETHUSDT"])
    market_data_intervals: list[str] = Field(default_factory=lambda: ["1m"])
    market_data_rest_base_url: str = "https://fapi.binance.com"
    market_data_ws_base_url: str = "wss://fstream.binance.com"
    market_data_http_timeout_seconds: float = 20.0
    market_data_ws_ping_interval_seconds: float = 20.0
    market_data_ws_ping_timeout_seconds: float = 20.0
    market_data_reconnect_initial_seconds: float = 1.0
    market_data_reconnect_max_seconds: float = 30.0
    market_data_depth_levels: int = 20
    market_data_depth_update_speed_ms: int = 100
    market_data_cache_ttl_seconds: int = 300
    market_data_funding_poll_seconds: int = 300
    market_data_open_interest_period: str = "5m"
    market_data_open_interest_poll_seconds: int = 300
    paper_initial_capital: Decimal = Decimal("100000")
    paper_spot_fee_bps: Decimal = Decimal("10")
    paper_spot_slippage_bps: Decimal = Decimal("5")
    paper_futures_fee_bps: Decimal = Decimal("4")
    paper_futures_slippage_bps: Decimal = Decimal("3")
    risk_kill_switch_enabled: bool = False
    risk_max_gross_exposure_fraction: Decimal = Decimal("0.70")
    risk_per_symbol_cap_fraction: Decimal = Decimal("0.20")
    risk_correlated_bucket_cap_fraction: Decimal = Decimal("0.35")
    risk_max_trade_risk_fraction: Decimal = Decimal("0.01")
    risk_daily_loss_limit_fraction: Decimal = Decimal("0.03")
    risk_stale_data_seconds: int = 180
    risk_max_estimated_slippage_bps: Decimal = Decimal("12")
    risk_budget_spot_trend_rotation_fraction: Decimal = Decimal("0.35")
    risk_budget_futures_momentum_orderflow_fraction: Decimal = Decimal("0.25")
    arbitrage_reference_notional: Decimal = Decimal("10000")
    arbitrage_min_net_edge_bps: Decimal = Decimal("0")
    arbitrage_max_quote_age_seconds: int = 120
    arbitrage_max_funding_age_seconds: int = 43200
    arbitrage_funding_horizon_hours: Decimal = Decimal("8")
    ml_artifact_root: str = "artifacts/ml"
    backtest_artifact_root: str = "artifacts/backtests"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str] | None) -> list[str]:
        if value in (None, ""):
            return []
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("market_data_symbols", "market_data_intervals", mode="before")
    @classmethod
    def parse_csv_list(cls, value: str | list[str] | None) -> list[str]:
        if value in (None, ""):
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
