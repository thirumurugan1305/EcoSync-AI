"""M4.2 Performance, Scalability, Reproducibility & Reliability Benchmark Runner.

Measures actual execution times (warm-up + 5 repetitions via time.perf_counter),
separating simulation/scheduling/sustainability execution from dashboard
service/export operations, and profiles memory stability via tracemalloc.
"""

from __future__ import annotations

import gc
import json
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path

from ecosync.config import load_config
from ecosync.dashboard.history import SimulationHistoryEntry, SimulationHistoryStore
from ecosync.dashboard.services import (
    build_comparison_table,
    build_workload_dataframe,
    export_run_report_csv,
)
from ecosync.environment import SyntheticEnvironmentGenerator
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import SimulationEngine, compare_schedulers
from ecosync.sustainability import DefaultSustainabilityEvaluator
from ecosync.workloads import WorkloadGenerator

WORKLOAD_SIZES = [30, 100, 250, 500]
REPEATS = 5


def main() -> None:
    cfg = load_config(Path(__file__).resolve().parents[1] / "config" / "default_config.yaml")
    env = SyntheticEnvironmentGenerator(
        env_config=cfg.environment, simulation_config=cfg.simulation
    ).generate()
    evaluator = DefaultSustainabilityEvaluator()
    engine = SimulationEngine(cfg.simulation)

    # Warm-up run
    warmup_jobs = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=30)
    _ = compare_schedulers(
        warmup_jobs,
        env,
        cfg.simulation,
        [FCFSScheduler(cfg.scheduler.enforce_deadlines), EcoSyncScheduler(cfg.scheduler)],
        evaluator,
    )

    print("=== M4.2 Scalability Benchmarks (Warm-up + 5 Repetitions) ===")
    print(
        f"Config: seed={cfg.simulation.seed}, slots={cfg.simulation.num_slots}x"
        f"{cfg.simulation.slot_duration_minutes}m, max_power={cfg.simulation.max_power_kw}kW, "
        f"GPUs={cfg.simulation.total_gpus}, CPUs={cfg.simulation.total_cpu_cores}, "
        f"RAM={cfg.simulation.total_memory_gb}GB\n"
    )

    for size in WORKLOAD_SIZES:
        jobs = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=size)
        fcfs_times_ms = []
        eco_times_ms = []
        dash_export_times_ms = []

        for _ in range(REPEATS):
            fcfs = FCFSScheduler(enforce_deadlines=cfg.scheduler.enforce_deadlines)
            t0 = time.perf_counter()
            res_fcfs = engine.run(jobs=jobs, environment=env, scheduler=fcfs)
            _ = evaluator.evaluate_detailed(res_fcfs)
            fcfs_times_ms.append((time.perf_counter() - t0) * 1000.0)

            eco = EcoSyncScheduler(config=cfg.scheduler)
            t1 = time.perf_counter()
            res_eco = engine.run(jobs=jobs, environment=env, scheduler=eco)
            _ = evaluator.evaluate_detailed(res_eco)
            eco_times_ms.append((time.perf_counter() - t1) * 1000.0)

        # Measure dashboard DataFrame + comparison table + CSV/JSON export separately
        comp_report = compare_schedulers(
            jobs,
            env,
            cfg.simulation,
            [
                FCFSScheduler(cfg.scheduler.enforce_deadlines),
                EcoSyncScheduler(cfg.scheduler),
            ],
            evaluator,
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            store = SimulationHistoryStore(Path(tmpdir) / "hist.json")
            for _ in range(REPEATS):
                t2 = time.perf_counter()
                _ = build_workload_dataframe(res_eco, env)
                _ = build_comparison_table(comp_report)
                entry = SimulationHistoryEntry(
                    run_id=store.next_run_id(),
                    timestamp_utc="2026-12-26 18:05 UTC",
                    scheduler_mode="comparison",
                    workload_count=size,
                    status="Completed",
                    comparison_rows=comp_report.to_dataframe().to_dict(orient="records"),
                )
                _ = export_run_report_csv(entry)
                _ = json.dumps(entry.model_dump())
                dash_export_times_ms.append((time.perf_counter() - t2) * 1000.0)

        print(f"--- Workload Size: {size} jobs ---")
        print(
            f"  FCFS Time (ms)    : median={statistics.median(fcfs_times_ms):.2f}, "
            f"min={min(fcfs_times_ms):.2f}, max={max(fcfs_times_ms):.2f}, "
            f"stdev={statistics.stdev(fcfs_times_ms):.2f}"
        )
        print(
            f"  EcoSync Time (ms) : median={statistics.median(eco_times_ms):.2f}, "
            f"min={min(eco_times_ms):.2f}, max={max(eco_times_ms):.2f}, "
            f"stdev={statistics.stdev(eco_times_ms):.2f}"
        )
        print(
            f"  Dash/Export (ms)  : median={statistics.median(dash_export_times_ms):.2f}, "
            f"min={min(dash_export_times_ms):.2f}, max={max(dash_export_times_ms):.2f}"
        )

        for sched_name, m in comp_report.metrics.items():
            print(
                f"  [{sched_name}] completed={m.completed_jobs}/{m.total_jobs}, "
                f"rejected={m.rejected_jobs}, missed={m.missed_deadlines}, "
                f"energy={m.total_energy_kwh:.2f}kWh, carbon={m.total_carbon_kg:.2f}kg, "
                f"water={m.total_cooling_water_liters:.2f}L, cost={m.total_electricity_cost:.2f}, "
                f"gpu={m.avg_gpu_utilization_pct:.2f}%, cpu={m.avg_cpu_utilization_pct:.2f}%, "
                f"peak={m.peak_power_kw:.2f}kW, wait={m.average_waiting_slots:.2f} slots"
            )
        print()

    # Reliability: Memory growth across 20 repeated 250-job comparison runs
    jobs_250 = WorkloadGenerator(cfg.workloads, cfg.simulation).generate(num_jobs=250)
    gc.collect()
    tracemalloc.start()
    snap_start = tracemalloc.take_snapshot()
    for _ in range(20):
        _ = compare_schedulers(
            jobs_250,
            env,
            cfg.simulation,
            [
                FCFSScheduler(cfg.scheduler.enforce_deadlines),
                EcoSyncScheduler(cfg.scheduler),
            ],
            evaluator,
        )
    gc.collect()
    snap_end = tracemalloc.take_snapshot()
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    diff_stats = snap_end.compare_to(snap_start, "lineno")
    net_delta_kb = sum(s.size_diff for s in diff_stats) / 1024.0
    print("=== Reliability: 20 Repeated 250-Job Runs (tracemalloc) ===")
    print(f"  Net Memory Delta : {net_delta_kb:+.2f} KB")
    print(f"  Current Traced   : {current_bytes / 1024.0:.2f} KB")
    print(f"  Peak Traced      : {peak_bytes / 1024.0:.2f} KB")


if __name__ == "__main__":
    main()
