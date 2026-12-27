"""Configuration schemas and YAML loader for EcoSync AI."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator


class SimulationConfig(BaseModel):
    """Time-slot and data-centre capacity configuration for the simulation."""

    seed: int = Field(default=42, ge=0)
    num_slots: int = Field(default=24, ge=1)
    slot_duration_minutes: int = Field(default=60, ge=1, le=1440)
    start_timestamp: datetime = Field(default_factory=lambda: datetime(2027, 1, 15, 0, 0, 0))
    max_power_kw: float = Field(default=500.0, gt=0.0)
    total_gpus: int = Field(default=64, ge=0)
    total_cpu_cores: int = Field(default=512, ge=1)
    total_memory_gb: float = Field(default=2048.0, gt=0.0)

    @property
    def slot_duration_hours(self) -> float:
        """Return the duration of a single time slot in hours."""
        return self.slot_duration_minutes / 60.0

    @property
    def total_duration_hours(self) -> float:
        """Return total simulated duration in hours."""
        return self.num_slots * self.slot_duration_hours


class WorkloadGenConfig(BaseModel):
    """Configurable parameters for synthetic workload generation."""

    num_jobs: int = Field(default=30, ge=0)
    urgent_ratio: float = Field(default=0.35, ge=0.0, le=1.0)
    default_arrival_window_slots: int = Field(default=18, ge=1)
    type_weights: Dict[str, float] = Field(
        default_factory=lambda: {
            "training": 0.25,
            "inference": 0.30,
            "fine_tuning": 0.20,
            "data_preprocessing": 0.15,
            "batch_evaluation": 0.10,
        }
    )
    duration_range_slots: Tuple[int, int] = Field(default=(1, 6))
    gpu_range: Tuple[int, int] = Field(default=(1, 8))
    cpu_cores_per_gpu: int = Field(default=8, ge=1)
    memory_gb_per_gpu: float = Field(default=32.0, gt=0.0)
    power_kw_per_gpu: float = Field(default=0.45, gt=0.0)
    flexible_slack_range_slots: Tuple[int, int] = Field(default=(2, 8))

    @field_validator("duration_range_slots", "gpu_range", "flexible_slack_range_slots")
    @classmethod
    def _validate_min_max_range(cls, value: Tuple[int, int]) -> Tuple[int, int]:
        low, high = value
        if low < 0 or high < low:
            raise ValueError(f"Invalid range {value}: expected 0 <= min <= max.")
        return value

    @model_validator(mode="after")
    def _validate_positive_ranges(self) -> "WorkloadGenConfig":
        if self.duration_range_slots[0] < 1:
            raise ValueError("duration_range_slots minimum must be at least 1 slot.")
        if sum(self.type_weights.values()) <= 0:
            raise ValueError("type_weights must sum to a positive value.")
        return self


class EnvironmentConfig(BaseModel):
    """Configurable parameters for synthetic environmental time-series data."""

    data_label: str = Field(default="SYNTHETIC_MODEL_DATA", min_length=1)
    base_electricity_price: float = Field(default=6.5, gt=0.0)
    price_amplitude: float = Field(default=2.5, ge=0.0)
    base_carbon_intensity: float = Field(default=520.0, gt=0.0)
    carbon_amplitude: float = Field(default=160.0, ge=0.0)
    base_temperature_c: float = Field(default=28.0)
    temp_amplitude: float = Field(default=7.0, ge=0.0)
    base_humidity_pct: float = Field(default=55.0, ge=0.0, le=100.0)
    humidity_amplitude: float = Field(default=15.0, ge=0.0, le=50.0)
    base_cooling_water_l_per_kwh: float = Field(default=1.4, gt=0.0)
    base_renewable_pct: float = Field(default=30.0, ge=0.0, le=100.0)
    renewable_peak_pct: float = Field(default=45.0, ge=0.0, le=100.0)


class SchedulerConfig(BaseModel):
    """Configurable multi-objective weights and policies for EcoSyncScheduler."""

    carbon_weight: float = Field(default=0.30, ge=0.0, le=10.0)
    water_weight: float = Field(default=0.20, ge=0.0, le=10.0)
    power_weight: float = Field(default=0.20, ge=0.0, le=10.0)
    cost_weight: float = Field(default=0.20, ge=0.0, le=10.0)
    efficiency_weight: float = Field(default=0.10, ge=0.0, le=10.0)
    starvation_aging_weight: float = Field(
        default=0.05,
        ge=0.0,
        le=1.0,
        description=(
            "Per-job waiting/deferral penalty applied to wait_ratio during candidate-slot "
            "scoring (discourages unnecessary deferral; does not reorder competing jobs)."
        ),
    )
    enforce_deadlines: bool = Field(default=True)

    @model_validator(mode="after")
    def _validate_weights(self) -> "SchedulerConfig":
        total = (
            self.carbon_weight
            + self.water_weight
            + self.power_weight
            + self.cost_weight
            + self.efficiency_weight
        )
        if total <= 0.0:
            raise ValueError(
                "At least one EcoSync scheduler objective weight must be positive."
            )
        return self


class EcoSyncConfig(BaseModel):
    """Top-level configuration container for EcoSync AI."""

    simulation: SimulationConfig = Field(default_factory=SimulationConfig)
    workloads: WorkloadGenConfig = Field(default_factory=WorkloadGenConfig)
    environment: EnvironmentConfig = Field(default_factory=EnvironmentConfig)
    scheduler: SchedulerConfig = Field(default_factory=SchedulerConfig)


def load_config(config_path: str | Path | None = None) -> EcoSyncConfig:
    """Load and validate EcoSyncConfig from a YAML file, or return defaults."""
    if config_path is None:
        return EcoSyncConfig()

    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        raw_data = yaml.safe_load(handle) or {}

    if not isinstance(raw_data, dict):
        raise ValueError(f"Configuration file must contain a YAML mapping: {path}")

    return EcoSyncConfig.model_validate(raw_data)
