"""M4.3 Independent Scientific & Mathematical Validation Tests.

All expected values in this module are hand-calculated from first principles
rather than derived by calling production calculation helpers.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from ecosync.config import SimulationConfig
from ecosync.environment import EnvironmentSeries, TimeSlotEnvironment
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import SimulationEngine, compare_schedulers
from ecosync.sustainability import DefaultSustainabilityEvaluator
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadJob,
    WorkloadPriority,
    WorkloadType,
)


def _make_env(
    prices: list[float],
    carbons: list[float],
    wues: list[float],
    slot_minutes: int = 60,
) -> EnvironmentSeries:
    start = datetime(2027, 6, 1, 0, 0, 0)
    slots = [
        TimeSlotEnvironment(
            slot_index=i,
            timestamp=start + timedelta(minutes=slot_minutes * i),
            electricity_price_per_kwh=prices[i],
            grid_carbon_intensity_gco2_per_kwh=carbons[i],
            outside_temp_c=25.0,
            relative_humidity_pct=50.0,
            cooling_water_factor_l_per_kwh=wues[i],
            renewable_availability_pct=40.0,
        )
        for i in range(len(prices))
    ]
    return EnvironmentSeries(slots=slots, slot_duration_minutes=slot_minutes)


def _make_job(
    job_id: str,
    arrival: int,
    duration: int,
    deadline: int,
    power_kw: float,
    gpus: int,
    cpus: int,
    mem: float = 32.0,
    priority: WorkloadPriority = WorkloadPriority.HIGH,
) -> WorkloadJob:
    return WorkloadJob(
        job_id=job_id,
        workload_type=WorkloadType.TRAINING,
        priority=priority,
        arrival_slot=arrival,
        duration_slots=duration,
        power_kw=power_kw,
        estimated_energy_kwh=power_kw * duration,
        compute=ComputeRequirement(gpu_count=gpus, cpu_cores=cpus, memory_gb=mem),
        deadline_slot=deadline,
    )


def test_hand_calculated_single_slot_energy_carbon_water_cost() -> None:
    """Validate 1-slot 25 kW * 0.5 h = 12.5 kWh against hand-calculated values."""
    # Hand calculation:
    # Duration = 30 min = 0.5 h
    # Energy = 25.0 kW * 0.5 h = 12.5 kWh
    # Carbon = 12.5 kWh * 640.0 gCO2/kWh / 1000 = 8.0 kg CO2e
    # Water  = 12.5 kWh * 1.6 L/kWh = 20.0 L
    # Cost   = 12.5 kWh * 7.2 /kWh = 90.0
    sim_cfg = SimulationConfig(
        num_slots=1,
        slot_duration_minutes=30,
        max_power_kw=100.0,
        total_gpus=8,
        total_cpu_cores=32,
        total_memory_gb=128.0,
    )
    env = _make_env(prices=[7.2], carbons=[640.0], wues=[1.6], slot_minutes=30)
    job = _make_job("J-HAND-1", arrival=0, duration=1, deadline=1, power_kw=25.0, gpus=4, cpus=16)

    res = SimulationEngine(sim_cfg).run(jobs=[job], environment=env, scheduler=FCFSScheduler())
    report = DefaultSustainabilityEvaluator().evaluate_detailed(res)

    assert report.dimensions.electricity_kwh == pytest.approx(12.5, abs=1e-6)
    assert report.dimensions.carbon_emissions_kg == pytest.approx(8.0, abs=1e-6)
    assert report.dimensions.cooling_water_liters == pytest.approx(20.0, abs=1e-6)
    assert report.dimensions.operational_cost == pytest.approx(90.0, abs=1e-6)
    assert report.average_power_kw == pytest.approx(25.0, abs=1e-6)
    assert report.peak_power_kw == pytest.approx(25.0, abs=1e-6)


def test_hand_calculated_multi_slot_varying_carbon_intensities() -> None:
    """Validate 2-slot job spanning 800 gCO2/kWh and 200 gCO2/kWh slots."""
    # Hand calculation:
    # Slot 0: 10 kW * 1.0 h = 10 kWh -> carbon = 10 * 800 / 1000 = 8.0 kg, water = 10 * 1.0 = 10 L, cost = 10 * 5.0 = 50
    # Slot 1: 10 kW * 1.0 h = 10 kWh -> carbon = 10 * 200 / 1000 = 2.0 kg, water = 10 * 2.0 = 20 L, cost = 10 * 9.0 = 90
    # Totals: 20.0 kWh, 10.0 kg CO2e, 30.0 L, 140.0 cost
    sim_cfg = SimulationConfig(
        num_slots=2, slot_duration_minutes=60, max_power_kw=50.0, total_gpus=4, total_cpu_cores=16
    )
    env = _make_env(prices=[5.0, 9.0], carbons=[800.0, 200.0], wues=[1.0, 2.0], slot_minutes=60)
    job = _make_job("J-MULTI", arrival=0, duration=2, deadline=2, power_kw=10.0, gpus=2, cpus=8)

    res = SimulationEngine(sim_cfg).run(jobs=[job], environment=env, scheduler=FCFSScheduler())
    report = DefaultSustainabilityEvaluator().evaluate_detailed(res)

    assert report.dimensions.electricity_kwh == pytest.approx(20.0, abs=1e-6)
    assert report.dimensions.carbon_emissions_kg == pytest.approx(10.0, abs=1e-6)
    assert report.dimensions.cooling_water_liters == pytest.approx(30.0, abs=1e-6)
    assert report.dimensions.operational_cost == pytest.approx(140.0, abs=1e-6)


def test_hand_calculated_zero_env_and_empty_workload() -> None:
    """Zero environmental factors and empty workloads yield exact zero metrics."""
    sim_cfg = SimulationConfig(num_slots=2, slot_duration_minutes=60, max_power_kw=50.0, total_gpus=4, total_cpu_cores=16)
    zero_env = _make_env(prices=[0.0, 0.0], carbons=[0.0, 0.0], wues=[0.0, 0.0], slot_minutes=60)

    # Empty workload
    res_empty = SimulationEngine(sim_cfg).run(jobs=[], environment=zero_env, scheduler=EcoSyncScheduler())
    rep_empty = DefaultSustainabilityEvaluator().evaluate_detailed(res_empty)
    assert rep_empty.dimensions.electricity_kwh == 0.0
    assert rep_empty.dimensions.carbon_emissions_kg == 0.0
    assert rep_empty.dimensions.cooling_water_liters == 0.0
    assert rep_empty.dimensions.operational_cost == 0.0
    assert rep_empty.avg_gpu_utilization_pct == 0.0
    assert rep_empty.avg_cpu_utilization_pct == 0.0
    assert rep_empty.dimensions.compute_efficiency_pct == 0.0


def test_hand_calculated_full_and_partial_compute_utilization() -> None:
    """Verify GPU/CPU utilization and 70/30 weighted compute efficiency formula."""
    sim_cfg = SimulationConfig(
        num_slots=2, slot_duration_minutes=60, max_power_kw=100.0, total_gpus=8, total_cpu_cores=32
    )
    env = _make_env(prices=[5.0, 5.0], carbons=[400.0, 400.0], wues=[1.5, 1.5])

    # Full utilization across both slots: 8/8 GPUs (100%), 32/32 CPUs (100%) -> 100.0%
    full_job = _make_job("J-FULL", arrival=0, duration=2, deadline=2, power_kw=20.0, gpus=8, cpus=32)
    rep_full = DefaultSustainabilityEvaluator().evaluate_detailed(
        SimulationEngine(sim_cfg).run([full_job], env, FCFSScheduler())
    )
    assert rep_full.avg_gpu_utilization_pct == pytest.approx(100.0, abs=1e-6)
    assert rep_full.avg_cpu_utilization_pct == pytest.approx(100.0, abs=1e-6)
    assert rep_full.dimensions.compute_efficiency_pct == pytest.approx(100.0, abs=1e-6)

    # Partial utilization: 4/8 GPUs (50%) and 8/32 CPUs (25%) across both slots -> 0.7*50 + 0.3*25 = 42.5%
    part_job = _make_job("J-PART", arrival=0, duration=2, deadline=2, power_kw=10.0, gpus=4, cpus=8)
    rep_part = DefaultSustainabilityEvaluator().evaluate_detailed(
        SimulationEngine(sim_cfg).run([part_job], env, FCFSScheduler())
    )
    assert rep_part.avg_gpu_utilization_pct == pytest.approx(50.0, abs=1e-6)
    assert rep_part.avg_cpu_utilization_pct == pytest.approx(25.0, abs=1e-6)
    assert rep_part.dimensions.compute_efficiency_pct == pytest.approx(42.5, abs=1e-6)


def test_sensitivity_analysis_monotonic_responses() -> None:
    """Sustainability metrics respond linearly/monotonically to carbon, WUE, price, and slot duration."""
    sim_cfg_60 = SimulationConfig(num_slots=4, slot_duration_minutes=60, max_power_kw=100.0, total_gpus=8, total_cpu_cores=32)
    sim_cfg_15 = SimulationConfig(num_slots=4, slot_duration_minutes=15, max_power_kw=100.0, total_gpus=8, total_cpu_cores=32)
    job = _make_job(
        "J-SENS", arrival=0, duration=2, deadline=4, power_kw=10.0, gpus=2, cpus=8, priority=WorkloadPriority.LOW
    )

    low_env = _make_env([4.0] * 4, [200.0] * 4, [1.0] * 4, slot_minutes=60)
    high_env = _make_env([8.0] * 4, [600.0] * 4, [2.0] * 4, slot_minutes=60)

    ev = DefaultSustainabilityEvaluator()
    rep_low = ev.evaluate_detailed(SimulationEngine(sim_cfg_60).run([job], low_env, EcoSyncScheduler()))
    rep_high = ev.evaluate_detailed(SimulationEngine(sim_cfg_60).run([job], high_env, EcoSyncScheduler()))

    assert rep_high.dimensions.carbon_emissions_kg == pytest.approx(3.0 * rep_low.dimensions.carbon_emissions_kg)
    assert rep_high.dimensions.cooling_water_liters == pytest.approx(2.0 * rep_low.dimensions.cooling_water_liters)
    assert rep_high.dimensions.operational_cost == pytest.approx(2.0 * rep_low.dimensions.operational_cost)

    # 15-min slots = 0.25x energy of 60-min slots for same slot count
    env_15 = _make_env([4.0] * 4, [200.0] * 4, [1.0] * 4, slot_minutes=15)
    rep_15 = ev.evaluate_detailed(SimulationEngine(sim_cfg_15).run([job], env_15, EcoSyncScheduler()))
    assert rep_15.dimensions.electricity_kwh == pytest.approx(0.25 * rep_low.dimensions.electricity_kwh)

    # Varying carbon allows EcoSync to outperform FCFS on carbon without changing energy
    varying_env = _make_env([6.0, 6.0, 6.0, 6.0], [800.0, 800.0, 200.0, 200.0], [1.5] * 4, slot_minutes=60)
    comp = compare_schedulers([job], varying_env, sim_cfg_60, [FCFSScheduler(), EcoSyncScheduler()])
    assert comp.metrics["EcoSync_MultiObjective"].total_energy_kwh == comp.metrics["FCFS_Baseline"].total_energy_kwh
    assert comp.metrics["EcoSync_MultiObjective"].total_carbon_kg < comp.metrics["FCFS_Baseline"].total_carbon_kg
