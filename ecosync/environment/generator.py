"""Synthetic environmental time-series generator and file loader.

IMPORTANT: Generated values are synthetic diurnal curves designed for
simulation and algorithmic testing. They do not represent actual Indian
electricity tariffs, grid carbon intensity, or water consumption data.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd

from ecosync.config.settings import EnvironmentConfig, SimulationConfig
from ecosync.environment.models import EnvironmentSeries, TimeSlotEnvironment


class SyntheticEnvironmentGenerator:
    """Generates reproducible synthetic time-slot environmental data."""

    def __init__(
        self,
        env_config: Optional[EnvironmentConfig] = None,
        simulation_config: Optional[SimulationConfig] = None,
        seed: Optional[int] = None,
    ) -> None:
        self.env_config = env_config or EnvironmentConfig()
        self.simulation_config = simulation_config or SimulationConfig()
        self.seed = seed if seed is not None else self.simulation_config.seed

    def generate(self) -> EnvironmentSeries:
        """Generate a synthetic EnvironmentSeries aligned to SimulationConfig."""
        rng = np.random.default_rng(self.seed)
        cfg = self.env_config
        sim_cfg = self.simulation_config

        slots: List[TimeSlotEnvironment] = []
        slot_delta = timedelta(minutes=sim_cfg.slot_duration_minutes)

        for idx in range(sim_cfg.num_slots):
            ts = sim_cfg.start_timestamp + idx * slot_delta
            hour_of_day = ts.hour + ts.minute / 60.0

            # Synthetic diurnal curves (peak afternoon temp/solar, evening price/carbon)
            solar_phase = np.sin(np.pi * max(0.0, min(1.0, (hour_of_day - 6.0) / 12.0)))
            diurnal_temp = -np.cos(2.0 * np.pi * (hour_of_day - 2.0) / 24.0)
            evening_peak = np.sin(2.0 * np.pi * (hour_of_day - 12.0) / 24.0)

            outside_temp = float(
                cfg.base_temperature_c
                + cfg.temp_amplitude * diurnal_temp
                + rng.normal(0.0, 0.6)
            )
            outside_temp = round(float(np.clip(outside_temp, -10.0, 52.0)), 2)

            humidity = float(
                cfg.base_humidity_pct
                - cfg.humidity_amplitude * diurnal_temp
                + rng.normal(0.0, 2.0)
            )
            humidity = round(float(np.clip(humidity, 10.0, 98.0)), 2)

            renewable_pct = float(
                cfg.base_renewable_pct
                + cfg.renewable_peak_pct * solar_phase
                + rng.normal(0.0, 2.5)
            )
            renewable_pct = round(float(np.clip(renewable_pct, 0.0, 100.0)), 2)

            # Higher renewable availability lowers synthetic carbon intensity
            carbon_intensity = float(
                cfg.base_carbon_intensity
                + cfg.carbon_amplitude * (0.4 * evening_peak - 0.6 * solar_phase)
                + rng.normal(0.0, 12.0)
            )
            carbon_intensity = round(max(50.0, carbon_intensity), 2)

            electricity_price = float(
                cfg.base_electricity_price
                + cfg.price_amplitude * evening_peak
                + rng.normal(0.0, 0.25)
            )
            electricity_price = round(max(1.0, electricity_price), 3)

            # Synthetic cooling-water factor increases modestly with ambient temperature & humidity
            temp_factor = max(0.0, (outside_temp - 20.0) * 0.03)
            humidity_factor = max(0.0, (humidity - 40.0) * 0.005)
            cooling_water = round(
                max(0.2, cfg.base_cooling_water_l_per_kwh + temp_factor + humidity_factor),
                3,
            )

            slots.append(
                TimeSlotEnvironment(
                    slot_index=idx,
                    timestamp=ts,
                    electricity_price_per_kwh=electricity_price,
                    grid_carbon_intensity_gco2_per_kwh=carbon_intensity,
                    outside_temp_c=outside_temp,
                    relative_humidity_pct=humidity,
                    cooling_water_factor_l_per_kwh=cooling_water,
                    renewable_availability_pct=renewable_pct,
                    is_synthetic=True,
                    data_source_label=cfg.data_label,
                )
            )

        return EnvironmentSeries(
            slots=slots,
            slot_duration_minutes=sim_cfg.slot_duration_minutes,
            is_synthetic=True,
            data_source_label=cfg.data_label,
        )


def load_environment_from_csv(
    csv_path: str | Path,
    slot_duration_minutes: int = 60,
    is_synthetic: bool = True,
    data_source_label: str = "SYNTHETIC_CSV_DATA",
) -> EnvironmentSeries:
    """Load and validate an EnvironmentSeries from a CSV file."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Environmental data CSV not found: {path}")

    df = pd.read_csv(path)
    required_columns = {
        "slot_index",
        "timestamp",
        "electricity_price_per_kwh",
        "grid_carbon_intensity_gco2_per_kwh",
        "outside_temp_c",
        "relative_humidity_pct",
        "cooling_water_factor_l_per_kwh",
        "renewable_availability_pct",
    }
    missing = required_columns - set(df.columns)
    if missing:
        raise ValueError(f"Missing required environmental columns: {sorted(missing)}")

    slots: List[TimeSlotEnvironment] = []
    for _, row in df.iterrows():
        slots.append(
            TimeSlotEnvironment(
                slot_index=int(row["slot_index"]),
                timestamp=pd.to_datetime(row["timestamp"]).to_pydatetime(),
                electricity_price_per_kwh=float(row["electricity_price_per_kwh"]),
                grid_carbon_intensity_gco2_per_kwh=float(
                    row["grid_carbon_intensity_gco2_per_kwh"]
                ),
                outside_temp_c=float(row["outside_temp_c"]),
                relative_humidity_pct=float(row["relative_humidity_pct"]),
                cooling_water_factor_l_per_kwh=float(row["cooling_water_factor_l_per_kwh"]),
                renewable_availability_pct=float(row["renewable_availability_pct"]),
                is_synthetic=bool(row.get("is_synthetic", is_synthetic)),
                data_source_label=str(row.get("data_source_label", data_source_label)),
            )
        )

    return EnvironmentSeries(
        slots=slots,
        slot_duration_minutes=slot_duration_minutes,
        is_synthetic=is_synthetic,
        data_source_label=data_source_label,
    )
