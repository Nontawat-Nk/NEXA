from __future__ import annotations

import tomllib
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, Field, field_validator, model_validator

from app.backtesting.types import SimulationParameters
from app.core.config import REPO_ROOT, Settings
from app.trading.types import StrategyName

SUPPORTED_MODELS = {"logistic_regression", "random_forest", "gradient_boosting"}


class SimulationOverrides(BaseModel):
    spot_fee_bps: Decimal | None = None
    spot_slippage_bps: Decimal | None = None
    futures_fee_bps: Decimal | None = None
    futures_slippage_bps: Decimal | None = None


class DatasetSplitConfig(BaseModel):
    train_fraction: float = 0.6
    validation_fraction: float = 0.2
    test_fraction: float = 0.2

    @model_validator(mode="after")
    def validate_sum(self) -> DatasetSplitConfig:
        total = self.train_fraction + self.validation_fraction + self.test_fraction
        if abs(total - 1.0) > 1e-9:
            raise ValueError("train_fraction + validation_fraction + test_fraction must equal 1.0")
        return self


class MlWalkForwardConfig(BaseModel):
    enabled: bool = False
    train_samples: int = 0
    test_samples: int = 0
    step_samples: int | None = None

    @model_validator(mode="after")
    def validate_window(self) -> MlWalkForwardConfig:
        if self.enabled:
            if self.train_samples <= 0:
                raise ValueError("train_samples must be positive when walk-forward is enabled")
            if self.test_samples <= 0:
                raise ValueError("test_samples must be positive when walk-forward is enabled")
            if self.step_samples is not None and self.step_samples <= 0:
                raise ValueError("step_samples must be positive when provided")
        return self


class MlTrainingConfig(BaseModel):
    run_name: str
    interval: str
    symbols: list[str] = Field(default_factory=list)
    strategies: list[StrategyName] = Field(default_factory=list)
    models: list[str] = Field(default_factory=lambda: ["logistic_regression", "random_forest", "gradient_boosting"])
    label_horizon_bars: int = 3
    positive_return_threshold_bps: float = 0.0
    prediction_threshold: float = 0.55
    output_root: str = "artifacts/ml"
    split: DatasetSplitConfig = Field(default_factory=DatasetSplitConfig)
    walk_forward: MlWalkForwardConfig = Field(default_factory=MlWalkForwardConfig)
    simulation: SimulationOverrides = Field(default_factory=SimulationOverrides)

    @field_validator("symbols", mode="before")
    @classmethod
    def normalize_symbols(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [item.strip().upper() for item in value.split(",") if item.strip()]
        return [item.upper() for item in value]

    @field_validator("models", mode="before")
    @classmethod
    def normalize_models(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            models = [item.strip() for item in value.split(",") if item.strip()]
        else:
            models = [str(item) for item in value]
        invalid = [model for model in models if model not in SUPPORTED_MODELS]
        if invalid:
            raise ValueError(f"unsupported model(s): {', '.join(invalid)}")
        return models

    @model_validator(mode="after")
    def validate_core(self) -> MlTrainingConfig:
        if not self.symbols:
            raise ValueError("at least one symbol is required")
        if not self.strategies:
            raise ValueError("at least one strategy is required")
        if self.label_horizon_bars <= 0:
            raise ValueError("label_horizon_bars must be positive")
        if not self.models:
            raise ValueError("at least one model is required")
        return self


def load_ml_training_config(path: str | Path) -> tuple[MlTrainingConfig, Path]:
    config_path = Path(path).resolve()
    payload = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return MlTrainingConfig.model_validate(payload), config_path


def resolve_ml_output_dir(config: MlTrainingConfig, *, output_root_override: str | None = None) -> Path:
    configured_root = Path(output_root_override or config.output_root)
    if configured_root.is_absolute():
        return (configured_root / config.run_name).resolve()
    return (REPO_ROOT / configured_root / config.run_name).resolve()


def build_simulation_parameters(config: MlTrainingConfig, settings: Settings) -> SimulationParameters:
    simulation = config.simulation
    return SimulationParameters(
        initial_capital=settings.paper_initial_capital,
        spot_fee_bps=simulation.spot_fee_bps or settings.paper_spot_fee_bps,
        spot_slippage_bps=simulation.spot_slippage_bps or settings.paper_spot_slippage_bps,
        futures_fee_bps=simulation.futures_fee_bps or settings.paper_futures_fee_bps,
        futures_slippage_bps=simulation.futures_slippage_bps or settings.paper_futures_slippage_bps,
    )
