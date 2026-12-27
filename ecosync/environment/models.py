"""Environmental data models for time-slot-based data-centre simulation.

All default generated series are synthetic and explicitly labeled as such.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List

import pandas as pd
from pydantic import BaseModel, Field, model_validator


class TimeSlotEnvironment(BaseModel):
    """Environmental and grid conditions for a single simulation time slot."""

    slot_index: int = Field(ge=0, description="Zero-based simulation time-slot index.")
    timestamp: datetime = Field(description="Start timestamp of this time slot.")
    electricity_price_per_kwh: float = Field(
        ge=0.0, description="Synthetic electricity price per kWh."
    )
    grid_carbon_intensity_gco2_per_kwh: float = Field(
        ge=0.0, description="Synthetic grid carbon intensity (gCO2eq/kWh)."
    )
    outside_temp_c: float = Field(
        ge=-50.0, le=65.0, description="Synthetic ambient outside temperature (°C)."
    )
    relative_humidity_pct: float = Field(
        ge=0.0, le=100.0, description="Synthetic relative humidity (%)."
    )
    cooling_water_factor_l_per_kwh: float = Field(
        ge=0.0,
        description="Synthetic cooling-water usage effectiveness input (L/kWh).",
    )
    renewable_availability_pct: float = Field(
        ge=0.0,
        le=100.0,
        description="Synthetic renewable energy availability share (%).",
    )
    is_synthetic: bool = Field(
        default=True,
        description="Explicit flag indicating synthetic model data.",
    )
    data_source_label: str = Field(
        default="SYNTHETIC_MODEL_DATA",
        min_length=1,
        description="Source label for provenance tracking.",
    )


class EnvironmentSeries(BaseModel):
    """Validated, ordered collection of time-slot environmental records."""

    slots: List[TimeSlotEnvironment] = Field(min_length=1)
    slot_duration_minutes: int = Field(default=60, ge=1, le=1440)
    is_synthetic: bool = Field(default=True)
    data_source_label: str = Field(default="SYNTHETIC_MODEL_DATA", min_length=1)

    @model_validator(mode="after")
    def _validate_contiguous_slots(self) -> "EnvironmentSeries":
        expected_indices = list(range(len(self.slots)))
        actual_indices = [slot.slot_index for slot in self.slots]
        if actual_indices != expected_indices:
            raise ValueError(
                f"EnvironmentSeries slot_index values must be contiguous 0..{len(self.slots) - 1}, "
                f"got {actual_indices}."
            )
        return self

    @property
    def num_slots(self) -> int:
        """Return total number of environmental time slots."""
        return len(self.slots)

    def get_slot(self, slot_index: int) -> TimeSlotEnvironment:
        """Retrieve environmental conditions for the given zero-based slot index."""
        if slot_index < 0 or slot_index >= len(self.slots):
            raise IndexError(
                f"slot_index {slot_index} out of range [0, {len(self.slots) - 1}]."
            )
        return self.slots[slot_index]

    def to_dataframe(self) -> pd.DataFrame:
        """Convert the environmental time series into a pandas DataFrame."""
        records: List[Dict[str, object]] = [slot.model_dump() for slot in self.slots]
        return pd.DataFrame(records)
