from __future__ import annotations

import tomllib
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.config import Settings
from app.trading.types import StrategyName

from app.backtesting.types import SimulationParameters


class SimulationOverrides(BaseModel):
    initial_capital: Decimal | None = None
    spot_fee_bps: Decimal | None = None
    spot_slippage_bps: Decimal | None = None
    futures_fee_bps: Decimal | None = None
    futures_slippage_bps: Decimal | None = None


class WalkForwardConfig(BaseModel):
    enabled: bool = False
    train_bars: int = 0
    test_bars: int = 0
    step_bars: int | None = None

    @model_validator(mode="after")
    def validate_window(self) -> WalkForwardConfig:
        if self.enabled:
            if self.train_bars < 0:
                raise ValueError("train_bars must be non-negative")
            if self.test_bars <= 0:
                raise ValueError("test_bars must be positive when walk-forward is enabled")
            if self.step_bars is not None and self.step_bars <= 0:
                raise ValueError("step_bars must be positive when provided")
        return self


class BacktestConfig(BaseModel):
    run_name: str
    interval: str
    symbols: list[str] = Field(default_factory=list)
    strategies: list[StrategyName] = Field(default_factory=list)
    start_time: datetime | None = None
    end_time: datetime | None = None
    output_root: str = "artifacts/backtests"
    simulation: SimulationOverrides = Field(default_factory=SimulationOverrides)
    walk_forward: WalkForwardConfig = Field(default_factory=WalkForwardConfig)

    @field_validator("symbols", mode="before")
    @classmethod
    def normalize_symbols(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip().upper() for item in value.split(",") if item.strip()]
        return [item.upper() for item in value]

    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def normalize_datetimes(cls, value: str | datetime | None) -> datetime | None:
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return value.astimezone(timezone.utc) if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else parsed.replace(tzinfo=timezone.utc)

    @model_validator(mode="after")
    def validate_core(self) -> BacktestConfig:
        if not self.symbols:
            raise ValueError("at least one symbol is required")
        if not self.strategies:
            raise ValueError("at least one strategy is required")
        if self.start_time and self.end_time and self.start_time >= self.end_time:
            raise ValueError("start_time must be earlier than end_time")
        return self


def load_backtest_config(path: str | Path) -> tuple[BacktestConfig, Path]:
    config_path = Path(path).resolve()
    payload = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return BacktestConfig.model_validate(payload), config_path


def resolve_output_dir(
    config: BacktestConfig,
    *,
    config_path: Path,
    output_root_override: str | None = None,
) -> Path:
    configured_root = output_root_override or config.output_root
    root_path = Path(configured_root)
    if not root_path.is_absolute():
        root_path = (config_path.parent / root_path).resolve()
    return (root_path / config.run_name).resolve()


def build_simulation_parameters(config: BacktestConfig, settings: Settings) -> SimulationParameters:
    simulation = config.simulation
    return SimulationParameters(
        initial_capital=simulation.initial_capital or settings.paper_initial_capital,
        spot_fee_bps=simulation.spot_fee_bps or settings.paper_spot_fee_bps,
        spot_slippage_bps=simulation.spot_slippage_bps or settings.paper_spot_slippage_bps,
        futures_fee_bps=simulation.futures_fee_bps or settings.paper_futures_fee_bps,
        futures_slippage_bps=simulation.futures_slippage_bps or settings.paper_futures_slippage_bps,
    )
