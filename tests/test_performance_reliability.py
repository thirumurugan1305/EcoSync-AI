"""M4.2 Reproducibility, non-mutation, export consistency, and memory reliability tests."""

from __future__ import annotations

import gc
import json
import tracemalloc
from pathlib import Path

from ecosync.config import load_config
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.services import execute_dashboard_simulation, export_run_report_csv
from ecosync.environment import SyntheticEnvironmentGenerator
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import compare_schedulers
from ecosync.workloads import WorkloadGenerator, WorkloadStatus


def test_repeated_runs_do_not_mutate_shared_input_jobs() -> None:
    """Running FCFS and EcoSync repeatedly leaves caller WorkloadJob objects untouched."""
    cfg = load_config("config/default_config.yaml")
    env = SyntheticEnvironmentGenerator(cfg.environment, cfg.simulation).generate()
    jobs = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=100)
    snapshot_before = [j.model_dump() for j in jobs]

    _ = compare_schedulers(
        jobs=jobs,
        environment=env,
        sim_config=cfg.simulation,
        schedulers=[
            FCFSScheduler(cfg.scheduler.enforce_deadlines),
            EcoSyncScheduler(cfg.scheduler),
        ],
    )
    snapshot_after = [j.model_dump() for j in jobs]
    assert snapshot_before == snapshot_after
    assert all(j.status == WorkloadStatus.PENDING for j in jobs)
    assert all(j.assigned_start_slot is None for j in jobs)


def test_reproducibility_across_workload_scales() -> None:
    """Identical seeds and configs produce bit-for-bit identical comparison metrics."""
    cfg = load_config("config/default_config.yaml")
    env_a = SyntheticEnvironmentGenerator(cfg.environment, cfg.simulation).generate()
    env_b = SyntheticEnvironmentGenerator(cfg.environment, cfg.simulation).generate()

    for size in (30, 100, 250):
        jobs_a = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=size)
        jobs_b = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=size)
        rep_a = compare_schedulers(
            jobs_a, env_a, cfg.simulation, [FCFSScheduler(), EcoSyncScheduler(cfg.scheduler)]
        )
        rep_b = compare_schedulers(
            jobs_b, env_b, cfg.simulation, [FCFSScheduler(), EcoSyncScheduler(cfg.scheduler)]
        )
        assert rep_a.metrics == rep_b.metrics


def test_history_and_csv_json_exports_match_simulation_results(tmp_path: Path) -> None:
    """Persisted history entries and CSV/JSON exports match underlying SimulationResult."""
    cfg = load_config("config/default_config.yaml")
    store = SimulationHistoryStore(tmp_path / "m42_history.json")

    s1 = execute_dashboard_simulation(cfg, scheduler_mode="comparison", history_store=store)
    s2 = execute_dashboard_simulation(cfg, scheduler_mode="ecosync", history_store=store)

    entries = store.list_entries()
    assert len(entries) == 2
    assert entries[0].run_id == s2.run_id
    assert entries[1].run_id == s1.run_id

    e1 = store.get_entry(s1.run_id)
    assert e1 is not None
    assert e1.energy_kwh == s1.primary_sustainability.dimensions.electricity_kwh
    assert e1.carbon_kg == s1.primary_sustainability.dimensions.carbon_emissions_kg

    csv_text = export_run_report_csv(e1)
    assert "FCFS_Baseline" in csv_text
    assert "EcoSync_MultiObjective" in csv_text
    assert f"{s1.primary_sustainability.dimensions.electricity_kwh}" in csv_text

    json_payload = json.loads(json.dumps(e1.model_dump()))
    assert json_payload["run_id"] == s1.run_id
    assert len(json_payload["comparison_rows"]) == 2


def test_memory_stability_across_repeated_simulation_runs() -> None:
    """Repeated 100-job simulation runs do not leak unbounded memory."""
    cfg = load_config("config/default_config.yaml")
    env = SyntheticEnvironmentGenerator(cfg.environment, cfg.simulation).generate()
    jobs = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=100)

    # Warm up once
    _ = compare_schedulers(
        jobs, env, cfg.simulation, [FCFSScheduler(), EcoSyncScheduler(cfg.scheduler)]
    )
    gc.collect()
    tracemalloc.start()
    snap_start = tracemalloc.take_snapshot()

    for _ in range(10):
        _ = compare_schedulers(
            jobs, env, cfg.simulation, [FCFSScheduler(), EcoSyncScheduler(cfg.scheduler)]
        )

    gc.collect()
    snap_end = tracemalloc.take_snapshot()
    tracemalloc.stop()

    net_delta_bytes = sum(s.size_diff for s in snap_end.compare_to(snap_start, "lineno"))
    # Net retained memory after GC across 10 runs should stay well under 512 KB
    assert net_delta_bytes < 512 * 1024
