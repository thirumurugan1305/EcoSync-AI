"""EcoSync AI — M1/M2 CLI entry point.

Runs a reproducible synthetic simulation and compares FCFS Baseline against
the EcoSync AI Multi-Objective Scheduler on identical inputs.
Note: The interactive Streamlit dashboard (M3) is not part of M2.
"""

from __future__ import annotations

from pathlib import Path

from ecosync.config import load_config
from ecosync.environment import SyntheticEnvironmentGenerator
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import compare_schedulers
from ecosync.workloads import WorkloadGenerator


def main() -> None:
    """Execute the M2 fair scheduler comparison and print a summary report."""
    config_path = Path(__file__).parent / "config" / "default_config.yaml"
    config = load_config(config_path)

    env_series = SyntheticEnvironmentGenerator(
        env_config=config.environment,
        simulation_config=config.simulation,
    ).generate()

    jobs = WorkloadGenerator(
        workload_config=config.workloads,
        simulation_config=config.simulation,
    ).generate()

    urgent_count = sum(1 for j in jobs if j.is_urgent)
    flexible_count = sum(1 for j in jobs if j.is_flexible)

    schedulers = [
        FCFSScheduler(enforce_deadlines=config.scheduler.enforce_deadlines),
        EcoSyncScheduler(config=config.scheduler),
    ]
    report = compare_schedulers(
        jobs=jobs,
        environment=env_series,
        sim_config=config.simulation,
        schedulers=schedulers,
    )

    print("=== EcoSync AI (M2: Scheduling & Optimisation Engine) ===")
    print(f"Data Source Label : {env_series.data_source_label} (synthetic)")
    print(
        f"Horizon           : {config.simulation.num_slots} slots x "
        f"{config.simulation.slot_duration_minutes} min "
        f"({config.simulation.total_duration_hours:.1f} h)"
    )
    print(
        f"Cluster Capacity  : {config.simulation.max_power_kw:.1f} kW | "
        f"{config.simulation.total_gpus} GPUs | "
        f"{config.simulation.total_cpu_cores} CPU cores | "
        f"{config.simulation.total_memory_gb:.0f} GB RAM"
    )
    print(
        f"Workloads         : {len(jobs)} total "
        f"({urgent_count} urgent, {flexible_count} flexible)"
    )
    print("\n--- Fair Comparison (Identical Synthetic Inputs) ---")
    for name, m in report.metrics.items():
        print(
            f"[{name}] completed={m.completed_jobs}/{m.total_jobs}, "
            f"rejected={m.rejected_jobs}, missed_deadlines={m.missed_deadlines}, "
            f"energy={m.total_energy_kwh:.2f} kWh, carbon={m.total_carbon_kg:.2f} kgCO2e, "
            f"water={m.total_cooling_water_liters:.2f} L, cost={m.total_electricity_cost:.2f}, "
            f"avg_power={m.average_power_kw:.2f} kW, peak_power={m.peak_power_kw:.2f} kW, "
            f"gpu_util={m.avg_gpu_utilization_pct:.2f}%, cpu_util={m.avg_cpu_utilization_pct:.2f}%, "
            f"avg_wait={m.average_waiting_slots:.2f} slots, avg_comp_slot={m.average_completion_slot:.2f}"
        )


if __name__ == "__main__":
    main()
