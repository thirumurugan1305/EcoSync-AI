"""Unit tests for time-slot generation, synthetic environmental data, and CSV loading."""

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from ecosync.config.settings import EnvironmentConfig, SimulationConfig
from ecosync.environment import (
    EnvironmentSeries,
    SyntheticEnvironmentGenerator,
    TimeSlotEnvironment,
    load_environment_from_csv,
)


def test_time_slot_generation_and_intervals() -> None:
    """SyntheticEnvironmentGenerator produces contiguous, properly spaced slots."""
    start = datetime(2027, 2, 1, 0, 0, 0)
    sim_cfg = SimulationConfig(
        num_slots=12,
        slot_duration_minutes=30,
        start_timestamp=start,
        seed=99,
    )
    env_cfg = EnvironmentConfig(data_label="SYNTHETIC_TEST_PROFILE")

    series = SyntheticEnvironmentGenerator(
        env_config=env_cfg, simulation_config=sim_cfg
    ).generate()

    assert series.num_slots == 12
    assert series.is_synthetic is True
    assert series.data_source_label == "SYNTHETIC_TEST_PROFILE"

    for idx in range(12):
        slot = series.get_slot(idx)
        assert slot.slot_index == idx
        assert slot.timestamp == start + timedelta(minutes=30 * idx)
        assert slot.electricity_price_per_kwh > 0
        assert slot.grid_carbon_intensity_gco2_per_kwh >= 0
        assert 0.0 <= slot.relative_humidity_pct <= 100.0
        assert 0.0 <= slot.renewable_availability_pct <= 100.0
        assert slot.cooling_water_factor_l_per_kwh >= 0.0
        assert slot.is_synthetic is True


def test_environmental_data_loading_from_csv(tmp_path: Path) -> None:
    """EnvironmentSeries loads and validates correctly from a CSV file."""
    csv_file = tmp_path / "env_synthetic.csv"
    df = pd.DataFrame(
        [
            {
                "slot_index": 0,
                "timestamp": "2027-02-01T00:00:00",
                "electricity_price_per_kwh": 5.5,
                "grid_carbon_intensity_gco2_per_kwh": 420.0,
                "outside_temp_c": 26.5,
                "relative_humidity_pct": 60.0,
                "cooling_water_factor_l_per_kwh": 1.35,
                "renewable_availability_pct": 35.0,
            },
            {
                "slot_index": 1,
                "timestamp": "2027-02-01T01:00:00",
                "electricity_price_per_kwh": 5.2,
                "grid_carbon_intensity_gco2_per_kwh": 400.0,
                "outside_temp_c": 25.8,
                "relative_humidity_pct": 62.0,
                "cooling_water_factor_l_per_kwh": 1.30,
                "renewable_availability_pct": 38.0,
            },
        ]
    )
    df.to_csv(csv_file, index=False)

    loaded = load_environment_from_csv(csv_file)
    assert loaded.num_slots == 2
    assert loaded.get_slot(1).electricity_price_per_kwh == 5.2
    assert loaded.is_synthetic is True


def test_environment_invalid_inputs(tmp_path: Path) -> None:
    """Missing CSV file, missing columns, or non-contiguous slots raise errors."""
    with pytest.raises(FileNotFoundError):
        load_environment_from_csv(tmp_path / "does_not_exist.csv")

    bad_csv = tmp_path / "bad_env.csv"
    pd.DataFrame([{"slot_index": 0, "timestamp": "2027-02-01T00:00:00"}]).to_csv(
        bad_csv, index=False
    )
    with pytest.raises(ValueError, match="Missing required environmental columns"):
        load_environment_from_csv(bad_csv)

    # Non-contiguous slot indices
    with pytest.raises(ValueError, match="contiguous"):
        EnvironmentSeries(
            slots=[
                TimeSlotEnvironment(
                    slot_index=0,
                    timestamp=datetime(2027, 2, 1, 0, 0, 0),
                    electricity_price_per_kwh=5.0,
                    grid_carbon_intensity_gco2_per_kwh=400.0,
                    outside_temp_c=25.0,
                    relative_humidity_pct=50.0,
                    cooling_water_factor_l_per_kwh=1.2,
                    renewable_availability_pct=30.0,
                ),
                TimeSlotEnvironment(
                    slot_index=2,
                    timestamp=datetime(2027, 2, 1, 2, 0, 0),
                    electricity_price_per_kwh=5.0,
                    grid_carbon_intensity_gco2_per_kwh=400.0,
                    outside_temp_c=25.0,
                    relative_humidity_pct=50.0,
                    cooling_water_factor_l_per_kwh=1.2,
                    renewable_availability_pct=30.0,
                ),
            ]
        )
