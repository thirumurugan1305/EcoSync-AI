"""M4.1 comprehensive system-level, edge-case, and scheduler invariant tests."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from ecosync.config import EcoSyncConfig, SimulationConfig, WorkloadGenConfig, load_config
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.services import (
    execute_dashboard_simulation,
    export_history_csv,
    export_run_report_csv,
)
from ecosync.environment import (
    EnvironmentSeries,
    SyntheticEnvironmentGenerator,
    TimeSlotEnvironment,
)
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import SimulationEngine, SimulationResult, compare_schedulers
from ecosync.sustainability import DefaultSustainabilityEvaluator
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadGenerator,
    WorkloadJob,
    WorkloadPriority,
    WorkloadStatus,
    WorkloadType,
)


def _assert_simulation_invariants(result: SimulationResult) -> None:
    """Verify strict capacity, deadline, accounting, and non-duplication invariants."""
    cap = result.capacity
    completed_ids = [j.job_id for j in result.completed_jobs]
    rejected_ids = [j.job_id for j in result.rejected_jobs]

    # No duplicate or lost jobs
    assert len(completed_ids) == len(set(completed_ids))
    assert len(rejected_ids) == len(set(rejected_ids))
    assert set(completed_ids).isdisjoint(set(rejected_ids))
    assert len(completed_ids) + len(rejected_ids) == len(result.jobs)

    # Every rejected job has an explicit rejection reason
    for j_id in rejected_ids:
        assert j_id in result.rejection_reasons
        assert result.rejection_reasons[j_id]

    # Every completed job executes within [arrival_slot, deadline_slot] and horizon
    for job in result.completed_jobs:
        assert job.assigned_start_slot is not None
        assert job.assigned_start_slot >= job.arrival_slot
        end_slot = job.assigned_start_slot + job.duration_slots
        assert end_slot <= result.simulation_config.num_slots
        assert end_slot <= job.deadline_slot

    # No slot exceeds power, GPU, CPU, or memory limits, and no duplicate active job IDs
    for slot in result.slot_states:
        assert slot.used_power_kw <= cap.max_power_kw + 1e-9
        assert slot.used_gpus <= cap.total_gpus
        assert slot.used_cpu_cores <= cap.total_cpu_cores
        assert slot.used_memory_gb <= cap.total_memory_gb + 1e-9
        assert len(slot.active_job_ids) == len(set(slot.active_job_ids))


def test_zero_workloads_and_one_workload_end_to_end(tmp_path: Path) -> None:
    """System handles 0 workloads and 1 workload cleanly across both schedulers."""
    sim_cfg = SimulationConfig(num_slots=12, seed=42)
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()

    # 0 workloads
    empty_jobs = WorkloadGenerator(simulation_config=sim_cfg).generate(num_jobs=0)
    assert empty_jobs == []
    report_empty = compare_schedulers(
        jobs=empty_jobs,
        environment=env,
        sim_config=sim_cfg,
        schedulers=[FCFSScheduler(), EcoSyncScheduler()],
    )
    for name, m in report_empty.metrics.items():
        assert m.total_jobs == 0
        assert m.completed_jobs == 0
        assert m.total_energy_kwh == 0.0
        assert m.total_carbon_kg == 0.0
        assert m.total_cooling_water_liters == 0.0
        assert m.total_electricity_cost == 0.0
        _assert_simulation_invariants(report_empty.simulation_results[name])

    # 1 workload via dashboard execution service
    cfg = EcoSyncConfig(
        simulation=sim_cfg,
        workloads=WorkloadGenConfig(num_jobs=1),
    )
    session = execute_dashboard_simulation(
        config=cfg,
        scheduler_mode="comparison",
        history_store=SimulationHistoryStore(tmp_path / "hist.json"),
    )
    assert len(session.primary_result.jobs) == 1
    assert session.comparison_report is not None
    for res in session.comparison_report.simulation_results.values():
        _assert_simulation_invariants(res)


def test_max_configured_workload_count_invariants() -> None:
    """500-workload stress batch satisfies all capacity, deadline, and fairness invariants."""
    sim_cfg = SimulationConfig(
        num_slots=24,
        slot_duration_minutes=60,
        max_power_kw=120.0,
        total_gpus=32,
        total_cpu_cores=256,
        total_memory_gb=1024.0,
        seed=42,
    )
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = WorkloadGenerator(
        workload_config=WorkloadGenConfig(num_jobs=500),
        simulation_config=sim_cfg,
    ).generate()
    assert len(jobs) == 500

    report = compare_schedulers(
        jobs=jobs,
        environment=env,
        sim_config=sim_cfg,
        schedulers=[FCFSScheduler(), EcoSyncScheduler()],
    )
    for res in report.simulation_results.values():
        _assert_simulation_invariants(res)

    # Determinism check with identical inputs
    report_repeat = compare_schedulers(
        jobs=jobs,
        environment=env,
        sim_config=sim_cfg,
        schedulers=[FCFSScheduler(), EcoSyncScheduler()],
    )
    assert report.metrics == report_repeat.metrics


@pytest.mark.parametrize(
    "bad_kwargs",
    [
        {"duration_slots": 0},
        {"duration_slots": -2},
        {"power_kw": 0.0},
        {"power_kw": -5.0},
        {"arrival_slot": -1},
    ],
)
def test_invalid_job_duration_power_and_arrival(bad_kwargs: dict) -> None:
    """Invalid duration, power, or arrival values fail Pydantic validation."""
    base = {
        "job_id": "J-INVALID",
        "workload_type": WorkloadType.INFERENCE,
        "priority": WorkloadPriority.MEDIUM,
        "arrival_slot": 0,
        "duration_slots": 2,
        "power_kw": 5.0,
        "estimated_energy_kwh": 10.0,
        "compute": ComputeRequirement(gpu_count=1, cpu_cores=4, memory_gb=16.0),
        "deadline_slot": 4,
    }
    base.update(bad_kwargs)
    with pytest.raises(ValidationError):
        WorkloadJob(**base)


@pytest.mark.parametrize(
    "bad_compute",
    [
        {"gpu_count": -1, "cpu_cores": 4, "memory_gb": 16.0},
        {"gpu_count": 1, "cpu_cores": 0, "memory_gb": 16.0},
        {"gpu_count": 1, "cpu_cores": 4, "memory_gb": 0.0},
        {"gpu_count": 1, "cpu_cores": 4, "memory_gb": -8.0},
    ],
)
def test_invalid_compute_requirements(bad_compute: dict) -> None:
    """Invalid GPU, CPU, or RAM requirements fail validation."""
    with pytest.raises(ValidationError):
        ComputeRequirement(**bad_compute)


def test_insufficient_resources_tight_deadlines_and_infeasible_windows() -> None:
    """Under heavy contention and tight deadlines, jobs are cleanly completed or rejected."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=30.0,
        total_gpus=4,
        total_cpu_cores=32,
        total_memory_gb=128.0,
    )
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()

    jobs = [
        WorkloadJob(
            job_id=f"J-TIGHT-{i}",
            workload_type=WorkloadType.TRAINING,
            priority=WorkloadPriority.HIGH,
            arrival_slot=0,
            duration_slots=2,
            power_kw=20.0,
            estimated_energy_kwh=40.0,
            compute=ComputeRequirement(gpu_count=2, cpu_cores=16, memory_gb=64.0),
            deadline_slot=2,
        )
        for i in range(4)
    ]
    # Add a job whose duration extends past simulation horizon
    jobs.append(
        WorkloadJob(
            job_id="J-HORIZON-EXCEED",
            workload_type=WorkloadType.INFERENCE,
            priority=WorkloadPriority.LOW,
            arrival_slot=3,
            duration_slots=2,
            power_kw=5.0,
            estimated_energy_kwh=10.0,
            compute=ComputeRequirement(gpu_count=1, cpu_cores=4, memory_gb=16.0),
            deadline_slot=5,
        )
    )

    report = compare_schedulers(
        jobs=jobs,
        environment=env,
        sim_config=sim_cfg,
        schedulers=[FCFSScheduler(), EcoSyncScheduler()],
    )
    for name, res in report.simulation_results.items():
        _assert_simulation_invariants(res)
        # Only 1 job of 20 kW fits in 30 kW power cap during slots [0, 2)
        assert len(res.completed_jobs) == 1
        assert len(res.rejected_jobs) == 4
        assert report.metrics[name].rejected_jobs == 4


def test_zero_carbon_zero_price_zero_water_and_invalid_env_values() -> None:
    """Zero carbon, zero price, and zero water factor are valid and yield zero impacts."""
    start = datetime(2027, 5, 1, 0, 0, 0)
    slots = [
        TimeSlotEnvironment(
            slot_index=i,
            timestamp=start + timedelta(hours=i),
            electricity_price_per_kwh=0.0,
            grid_carbon_intensity_gco2_per_kwh=0.0,
            outside_temp_c=20.0,
            relative_humidity_pct=50.0,
            cooling_water_factor_l_per_kwh=0.0,
            renewable_availability_pct=100.0,
        )
        for i in range(4)
    ]
    env = EnvironmentSeries(slots=slots, slot_duration_minutes=60)
    sim_cfg = SimulationConfig(num_slots=4, max_power_kw=100.0, total_gpus=8)
    job = WorkloadJob(
        job_id="J-ZERO-ENV",
        workload_type=WorkloadType.INFERENCE,
        priority=WorkloadPriority.MEDIUM,
        arrival_slot=0,
        duration_slots=2,
        power_kw=10.0,
        estimated_energy_kwh=20.0,
        compute=ComputeRequirement(gpu_count=2, cpu_cores=8, memory_gb=32.0),
        deadline_slot=4,
    )

    res = SimulationEngine(sim_cfg).run(
        jobs=[job], environment=env, scheduler=EcoSyncScheduler()
    )
    sust = DefaultSustainabilityEvaluator().evaluate_detailed(res)
    assert sust.dimensions.electricity_kwh == pytest.approx(20.0)
    assert sust.dimensions.carbon_emissions_kg == 0.0
    assert sust.dimensions.cooling_water_liters == 0.0
    assert sust.dimensions.operational_cost == 0.0

    # Invalid environmental bounds
    for bad_field in (
        {"outside_temp_c": 100.0},
        {"relative_humidity_pct": 120.0},
        {"grid_carbon_intensity_gco2_per_kwh": -1.0},
        {"cooling_water_factor_l_per_kwh": -0.1},
        {"electricity_price_per_kwh": -1.0},
    ):
        kwargs = {
            "slot_index": 0,
            "timestamp": start,
            "electricity_price_per_kwh": 5.0,
            "grid_carbon_intensity_gco2_per_kwh": 400.0,
            "outside_temp_c": 25.0,
            "relative_humidity_pct": 50.0,
            "cooling_water_factor_l_per_kwh": 1.2,
            "renewable_availability_pct": 30.0,
        }
        kwargs.update(bad_field)
        with pytest.raises(ValidationError):
            TimeSlotEnvironment(**kwargs)


def test_missing_or_invalid_configs_and_dashboard_form_validation(tmp_path: Path) -> None:
    """Missing config files, invalid YAML, and invalid form values raise explicit errors."""
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing_config.yaml")

    bad_yaml = tmp_path / "bad.yaml"
    bad_yaml.write_text("- not_a_mapping\n", encoding="utf-8")
    with pytest.raises(ValueError, match="YAML mapping"):
        load_config(bad_yaml)

    # Invalid dashboard form inputs
    for bad_cfg in (
        {"simulation": {"num_slots": 0}},
        {"simulation": {"max_power_kw": -10.0}},
        {"workloads": {"num_jobs": -1}},
        {"workloads": {"urgent_ratio": 1.5}},
        {
            "scheduler": {
                "carbon_weight": 0.0,
                "water_weight": 0.0,
                "power_weight": 0.0,
                "cost_weight": 0.0,
                "efficiency_weight": 0.0,
            }
        },
    ):
        with pytest.raises(ValidationError):
            EcoSyncConfig.model_validate(bad_cfg)


def test_repeated_simulation_runs_history_persistence_and_exports(tmp_path: Path) -> None:
    """Repeated simulation runs and failed runs persist sequentially and export cleanly."""
    hist_path = tmp_path / "history.json"
    store = SimulationHistoryStore(hist_path)
    assert store.list_entries() == []

    cfg = load_config("config/default_config.yaml")
    s1 = execute_dashboard_simulation(cfg, scheduler_mode="ecosync", history_store=store)
    s2 = execute_dashboard_simulation(cfg, scheduler_mode="fcfs", history_store=store)
    with pytest.raises(ValueError):
        execute_dashboard_simulation(cfg, scheduler_mode="bad_mode", history_store=store)

    # Reload from fresh store instance to verify disk persistence
    reloaded_store = SimulationHistoryStore(hist_path)
    entries = reloaded_store.list_entries()
    assert [e.run_id for e in entries] == ["SIM-2026-003", s2.run_id, s1.run_id]
    assert entries[0].status == "Failed"
    assert entries[1].status == "Completed"
    assert entries[2].status == "Completed"

    summary_csv = export_history_csv(entries)
    assert "SIM-2026-001" in summary_csv
    assert "SIM-2026-003" in summary_csv
    assert "SIM-2026-001" in export_run_report_csv(entries[2])
