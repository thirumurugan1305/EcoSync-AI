"""Unit tests for M2 sustainability and operational metric calculations."""

from datetime import datetime, timedelta

import pytest

from ecosync.config.settings import SimulationConfig
from ecosync.environment import EnvironmentSeries, TimeSlotEnvironment
from ecosync.scheduling import FCFSScheduler
from ecosync.simulation import SimulationEngine
from ecosync.sustainability import (
    DefaultSustainabilityEvaluator,
    calculate_carbon_emissions_kg,
    calculate_cooling_water_liters,
    calculate_electricity_cost,
    calculate_slot_energy_kwh,
)
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadJob,
    WorkloadPriority,
    WorkloadType,
)


def _build_env(num_slots: int = 4) -> EnvironmentSeries:
    start = datetime(2027, 3, 1, 0, 0, 0)
    return EnvironmentSeries(
        slots=[
            TimeSlotEnvironment(
                slot_index=i,
                timestamp=start + timedelta(minutes=30 * i),
                electricity_price_per_kwh=6.0,
                grid_carbon_intensity_gco2_per_kwh=500.0,
                outside_temp_c=27.0,
                relative_humidity_pct=50.0,
                cooling_water_factor_l_per_kwh=1.5,
                renewable_availability_pct=25.0,
            )
            for i in range(num_slots)
        ],
        slot_duration_minutes=30,
    )


def test_energy_carbon_water_cost_formulas() -> None:
    """Verify kW vs kWh conversion and carbon, water, and cost calculations."""
    # 10 kW for 0.5 hours (30 min) = 5.0 kWh
    energy_kwh = calculate_slot_energy_kwh(power_kw=10.0, slot_duration_hours=0.5)
    assert energy_kwh == pytest.approx(5.0)

    # 5.0 kWh * (500 gCO2/kWh / 1000) = 2.5 kg CO2e
    carbon_kg = calculate_carbon_emissions_kg(
        energy_kwh=energy_kwh, grid_carbon_intensity_gco2_per_kwh=500.0
    )
    assert carbon_kg == pytest.approx(2.5)

    # 5.0 kWh * 1.5 L/kWh = 7.5 L
    water_l = calculate_cooling_water_liters(
        energy_kwh=energy_kwh, cooling_water_factor_l_per_kwh=1.5
    )
    assert water_l == pytest.approx(7.5)

    # 5.0 kWh * 6.0 / kWh = 30.0
    cost = calculate_electricity_cost(
        energy_kwh=energy_kwh, electricity_price_per_kwh=6.0
    )
    assert cost == pytest.approx(30.0)


def test_default_sustainability_evaluator_end_to_end() -> None:
    """DefaultSustainabilityEvaluator computes all 5 dimensions accurately."""
    sim_cfg = SimulationConfig(
        num_slots=2,
        slot_duration_minutes=30,
        max_power_kw=100.0,
        total_gpus=8,
        total_cpu_cores=32,
        total_memory_gb=128.0,
    )
    env = _build_env(num_slots=2)
    job = WorkloadJob(
        job_id="J-EVAL-1",
        workload_type=WorkloadType.INFERENCE,
        priority=WorkloadPriority.HIGH,
        arrival_slot=0,
        duration_slots=2,
        power_kw=20.0,
        estimated_energy_kwh=20.0,  # 20 kW * 1.0 h total
        compute=ComputeRequirement(gpu_count=4, cpu_cores=16, memory_gb=64.0),
        deadline_slot=2,
    )

    result = SimulationEngine(sim_cfg).run(
        jobs=[job], environment=env, scheduler=FCFSScheduler()
    )
    report = DefaultSustainabilityEvaluator().evaluate_detailed(result)

    # Total energy = 2 slots * (20 kW * 0.5 h) = 20 kWh
    assert report.dimensions.electricity_kwh == pytest.approx(20.0)
    assert report.dimensions.carbon_emissions_kg == pytest.approx(10.0)
    assert report.dimensions.cooling_water_liters == pytest.approx(30.0)
    assert report.dimensions.operational_cost == pytest.approx(120.0)
    assert report.avg_gpu_utilization_pct == pytest.approx(50.0)
    assert report.avg_cpu_utilization_pct == pytest.approx(50.0)
    assert report.dimensions.compute_efficiency_pct == pytest.approx(50.0)
    assert report.is_synthetic is True


def test_sustainability_invalid_negative_inputs() -> None:
    """Negative power, energy, or intensity inputs raise ValueError."""
    with pytest.raises(ValueError):
        calculate_slot_energy_kwh(power_kw=-1.0, slot_duration_hours=1.0)
    with pytest.raises(ValueError):
        calculate_carbon_emissions_kg(energy_kwh=5.0, grid_carbon_intensity_gco2_per_kwh=-10.0)
    with pytest.raises(ValueError):
        calculate_cooling_water_liters(energy_kwh=5.0, cooling_water_factor_l_per_kwh=-0.5)
    with pytest.raises(ValueError):
        calculate_electricity_cost(energy_kwh=5.0, electricity_price_per_kwh=-2.0)


def test_sustainability_zero_and_subhour_slot_conversions() -> None:
    """Zero power yields zero impacts; 15-min slot converts kW to kWh accurately."""
    assert calculate_slot_energy_kwh(power_kw=0.0, slot_duration_hours=0.25) == 0.0
    assert calculate_carbon_emissions_kg(energy_kwh=0.0, grid_carbon_intensity_gco2_per_kwh=500.0) == 0.0
    assert calculate_cooling_water_liters(energy_kwh=0.0, cooling_water_factor_l_per_kwh=1.5) == 0.0
    assert calculate_electricity_cost(energy_kwh=0.0, electricity_price_per_kwh=6.0) == 0.0

    # 40 kW over 15 minutes (0.25 h) = 10.0 kWh
    assert calculate_slot_energy_kwh(power_kw=40.0, slot_duration_hours=0.25) == pytest.approx(10.0)
