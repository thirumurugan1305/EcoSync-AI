"""Pure-Python data preparation and simulation execution services for M3.

All scheduling, capacity checking, and sustainability math delegates directly
to the verified M1 and M2 modules—never duplicated in UI code.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

from ecosync.config import EcoSyncConfig
from ecosync.dashboard.history import SimulationHistoryEntry, SimulationHistoryStore
from ecosync.environment import EnvironmentSeries, SyntheticEnvironmentGenerator
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import (
    ComparisonReport,
    SimulationEngine,
    SimulationResult,
    compare_schedulers,
)
from ecosync.sustainability import (
    DefaultSustainabilityEvaluator,
    DetailedSustainabilityReport,
    evaluate_slot_impacts,
)
from ecosync.workloads import WorkloadGenerator, WorkloadJob, WorkloadStatus


@dataclass
class DashboardSessionData:
    """Complete output bundle held in dashboard session state."""

    run_id: str
    timestamp_utc: str
    config: EcoSyncConfig
    environment: EnvironmentSeries
    jobs: List[WorkloadJob]
    scheduler_mode: str
    primary_scheduler_name: str
    primary_result: SimulationResult
    primary_sustainability: DetailedSustainabilityReport
    comparison_report: Optional[ComparisonReport] = None


def execute_dashboard_simulation(
    config: EcoSyncConfig,
    scheduler_mode: str = "comparison",
    history_store: Optional[SimulationHistoryStore] = None,
) -> DashboardSessionData:
    """Execute a real M1/M2 simulation run and optionally persist to history."""
    timestamp_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    run_id = history_store.next_run_id() if history_store else "SIM-LIVE-001"

    try:
        env_series = SyntheticEnvironmentGenerator(
            env_config=config.environment,
            simulation_config=config.simulation,
        ).generate()
        jobs = WorkloadGenerator(
            workload_config=config.workloads,
            simulation_config=config.simulation,
        ).generate()

        evaluator = DefaultSustainabilityEvaluator()
        urgent_count = sum(1 for j in jobs if j.is_urgent)
        flexible_count = sum(1 for j in jobs if j.is_flexible)

        comparison_report: Optional[ComparisonReport] = None
        if scheduler_mode == "comparison":
            fcfs = FCFSScheduler(enforce_deadlines=config.scheduler.enforce_deadlines)
            ecosync = EcoSyncScheduler(config=config.scheduler)
            comparison_report = compare_schedulers(
                jobs=jobs,
                environment=env_series,
                sim_config=config.simulation,
                schedulers=[fcfs, ecosync],
                evaluator=evaluator,
            )
            primary_name = ecosync.name
            primary_result = comparison_report.simulation_results[primary_name]
            primary_sust = evaluator.evaluate_detailed(primary_result)
        elif scheduler_mode == "fcfs":
            fcfs = FCFSScheduler(enforce_deadlines=config.scheduler.enforce_deadlines)
            primary_name = fcfs.name
            primary_result = SimulationEngine(config.simulation).run(
                jobs=jobs, environment=env_series, scheduler=fcfs
            )
            primary_sust = evaluator.evaluate_detailed(primary_result)
        elif scheduler_mode == "ecosync":
            ecosync = EcoSyncScheduler(config=config.scheduler)
            primary_name = ecosync.name
            primary_result = SimulationEngine(config.simulation).run(
                jobs=jobs, environment=env_series, scheduler=ecosync
            )
            primary_sust = evaluator.evaluate_detailed(primary_result)
        else:
            raise ValueError(f"Unsupported scheduler_mode: {scheduler_mode}")

        if history_store is not None:
            comp_rows = (
                comparison_report.to_dataframe().to_dict(orient="records")
                if comparison_report is not None
                else []
            )
            history_store.add_entry(
                SimulationHistoryEntry(
                    run_id=run_id,
                    timestamp_utc=timestamp_utc,
                    scheduler_mode=scheduler_mode,
                    workload_count=len(jobs),
                    urgent_count=urgent_count,
                    flexible_count=flexible_count,
                    status="Completed",
                    energy_kwh=primary_sust.dimensions.electricity_kwh,
                    carbon_kg=primary_sust.dimensions.carbon_emissions_kg,
                    water_liters=primary_sust.dimensions.cooling_water_liters,
                    cost=primary_sust.dimensions.operational_cost,
                    avg_gpu_util_pct=primary_sust.avg_gpu_utilization_pct,
                    completed_jobs=len(primary_result.completed_jobs),
                    rejected_jobs=len(primary_result.rejected_jobs),
                    missed_deadlines=len(primary_result.missed_deadline_jobs),
                    seed=config.simulation.seed,
                    num_slots=config.simulation.num_slots,
                    slot_duration_minutes=config.simulation.slot_duration_minutes,
                    is_synthetic=True,
                    comparison_rows=comp_rows,
                )
            )

        return DashboardSessionData(
            run_id=run_id,
            timestamp_utc=timestamp_utc,
            config=config,
            environment=env_series,
            jobs=jobs,
            scheduler_mode=scheduler_mode,
            primary_scheduler_name=primary_name,
            primary_result=primary_result,
            primary_sustainability=primary_sust,
            comparison_report=comparison_report,
        )
    except Exception as exc:
        if history_store is not None:
            history_store.add_entry(
                SimulationHistoryEntry(
                    run_id=run_id,
                    timestamp_utc=timestamp_utc,
                    scheduler_mode=scheduler_mode,
                    workload_count=config.workloads.num_jobs,
                    status="Failed",
                    seed=config.simulation.seed,
                    num_slots=config.simulation.num_slots,
                    slot_duration_minutes=config.simulation.slot_duration_minutes,
                    is_synthetic=True,
                    error_message=str(exc),
                )
            )
        raise


def explain_job_decision(job: WorkloadJob, environment: EnvironmentSeries) -> str:
    """Generate a factual rationale for a job's scheduled slot from actual data."""
    if job.status == WorkloadStatus.REJECTED or job.assigned_start_slot is None:
        return "Rejected: no feasible slot satisfied capacity and deadline constraints."

    start = job.assigned_start_slot
    wait = start - job.arrival_slot
    if job.is_urgent:
        if wait == 0:
            return (
                f"Urgent immediate dispatch at slot {start} (0 slots wait) to protect "
                f"deadline at slot {job.deadline_slot}."
            )
        return (
            f"Urgent dispatch at earliest feasible slot {start} (+{wait} slot wait due "
            f"to capacity limits; deadline slot {job.deadline_slot})."
        )

    if wait == 0:
        return (
            f"Flexible job executed at arrival slot {start} (already optimal or tightest "
            f"feasible window within deadline slot {job.deadline_slot})."
        )

    arr_env = environment.get_slot(job.arrival_slot)
    run_env = environment.get_slot(start)
    carbon_diff = run_env.grid_carbon_intensity_gco2_per_kwh - arr_env.grid_carbon_intensity_gco2_per_kwh
    price_diff = run_env.electricity_price_per_kwh - arr_env.electricity_price_per_kwh
    return (
        f"Flexible job shifted +{wait} slots (slot {job.arrival_slot} -> {start}, "
        f"deadline {job.deadline_slot}); slot carbon delta {carbon_diff:+.1f} gCO2/kWh, "
        f"tariff delta {price_diff:+.2f}/kWh."
    )


def build_workload_dataframe(
    result: SimulationResult,
    environment: EnvironmentSeries,
    search_query: str = "",
    class_filter: str = "All",
    type_filter: str = "All",
    priority_filter: str = "All",
    status_filter: str = "All",
) -> pd.DataFrame:
    """Build a filtered DataFrame of workloads for Page 2 (Workload Management)."""
    rows: List[Dict[str, Any]] = []
    slot_mins = result.simulation_config.slot_duration_minutes

    for job in result.jobs:
        job_class = "Urgent" if job.is_urgent else "Flexible"
        w_type = job.workload_type.value.replace("_", " ").title()
        priority = job.priority.value.title()
        status = job.status.value.title()

        if class_filter != "All" and job_class != class_filter:
            continue
        if type_filter != "All" and w_type != type_filter:
            continue
        if priority_filter != "All" and priority != priority_filter:
            continue
        if status_filter != "All" and status != status_filter:
            continue
        if search_query.strip():
            q = search_query.strip().lower()
            if q not in job.job_id.lower() and q not in w_type.lower():
                continue

        rows.append(
            {
                "job_id": job.job_id,
                "workload_name": f"{w_type}-{job.job_id.split('-')[-1]}",
                "workload_type": w_type,
                "priority": priority,
                "classification": job_class,
                "arrival_slot": job.arrival_slot,
                "deadline_slot": job.deadline_slot,
                "assigned_start_slot": job.assigned_start_slot,
                "duration_slots": job.duration_slots,
                "duration_minutes": job.duration_slots * slot_mins,
                "gpus": job.compute.gpu_count,
                "cpu_cores": job.compute.cpu_cores,
                "memory_gb": job.compute.memory_gb,
                "power_kw": job.power_kw,
                "energy_kwh": job.estimated_energy_kwh,
                "status": status,
                "rationale": explain_job_decision(job, environment),
            }
        )

    return pd.DataFrame(rows)


def build_slot_sustainability_series(result: SimulationResult) -> pd.DataFrame:
    """Compute per-slot energy, carbon, water, cost, and utilization DataFrame."""
    slot_hours = result.simulation_config.slot_duration_hours
    cap = result.capacity
    rows: List[Dict[str, Any]] = []

    for s in result.slot_states:
        energy_kwh, carbon_kg, water_l, cost = evaluate_slot_impacts(
            power_kw=s.used_power_kw,
            slot_duration_hours=slot_hours,
            env=s.environment,
        )
        gpu_pct = (s.used_gpus / cap.total_gpus * 100.0) if cap.total_gpus > 0 else 0.0
        cpu_pct = (s.used_cpu_cores / cap.total_cpu_cores) * 100.0
        mem_pct = (s.used_memory_gb / cap.total_memory_gb) * 100.0
        rows.append(
            {
                "slot_index": s.slot_index,
                "timestamp": s.environment.timestamp.strftime("%H:%M"),
                "active_jobs": len(s.active_job_ids),
                "used_power_kw": round(s.used_power_kw, 3),
                "energy_kwh": round(energy_kwh, 4),
                "carbon_kg": round(carbon_kg, 4),
                "water_liters": round(water_l, 4),
                "cost": round(cost, 4),
                "grid_carbon_gco2_kwh": s.environment.grid_carbon_intensity_gco2_per_kwh,
                "electricity_price_kwh": s.environment.electricity_price_per_kwh,
                "wue_l_kwh": s.environment.cooling_water_factor_l_per_kwh,
                "renewable_pct": s.environment.renewable_availability_pct,
                "gpu_util_pct": round(gpu_pct, 2),
                "cpu_util_pct": round(cpu_pct, 2),
                "mem_util_pct": round(mem_pct, 2),
            }
        )
    return pd.DataFrame(rows)


def build_comparison_table(report: ComparisonReport) -> pd.DataFrame:
    """Build a fair comparison table with absolute values, % delta, and better indicator."""
    fcfs = report.metrics.get("FCFS_Baseline")
    eco = report.metrics.get("EcoSync_MultiObjective")
    if fcfs is None or eco is None:
        return report.to_dataframe()

    # (label, field, unit, lower_is_better: Optional[bool])
    specs = [
        ("Completed Workloads", "completed_jobs", "jobs", False),
        ("Rejected Workloads", "rejected_jobs", "jobs", True),
        ("Missed Deadlines", "missed_deadlines", "jobs", True),
        ("Total Energy Consumption", "total_energy_kwh", "kWh", True),
        ("Carbon Emissions", "total_carbon_kg", "kg CO2e", True),
        ("Cooling-Water Consumption", "total_cooling_water_liters", "L", True),
        ("Electricity Cost", "total_electricity_cost", "currency", True),
        ("Average Power Demand", "average_power_kw", "kW", True),
        ("Peak Power Demand", "peak_power_kw", "kW", True),
        ("Average GPU Utilisation", "avg_gpu_utilization_pct", "%", False),
        ("Average CPU Utilisation", "avg_cpu_utilization_pct", "%", False),
        ("Average Waiting Time", "average_waiting_slots", "slots", True),
        ("Average Completion Slot", "average_completion_slot", "slot", True),
    ]

    rows: List[Dict[str, Any]] = []
    for label, field, unit, lower_is_better in specs:
        v_fcfs = float(getattr(fcfs, field))
        v_eco = float(getattr(eco, field))
        diff = v_eco - v_fcfs
        pct_diff = (diff / v_fcfs * 100.0) if abs(v_fcfs) > 1e-9 else 0.0

        if abs(diff) <= 1e-9:
            better = "Tied"
        elif lower_is_better:
            better = "EcoSync AI" if v_eco < v_fcfs else "FCFS Baseline"
        else:
            better = "EcoSync AI" if v_eco > v_fcfs else "FCFS Baseline"

        rows.append(
            {
                "Metric": label,
                "FCFS Baseline": round(v_fcfs, 2),
                "EcoSync AI": round(v_eco, 2),
                "Delta (EcoSync - FCFS)": f"{diff:+.2f}",
                "Delta (%)": f"{pct_diff:+.2f}%",
                "Unit": unit,
                "Favourable": better,
            }
        )
    return pd.DataFrame(rows)


def build_timeline_records(result: SimulationResult) -> pd.DataFrame:
    """Build timeline records for Page 4 (Scheduling Insights) from actual scheduled jobs."""
    rows: List[Dict[str, Any]] = []
    for job in result.completed_jobs:
        if job.assigned_start_slot is None:
            continue
        start = job.assigned_start_slot
        end = start + job.duration_slots
        category = "Urgent (Immediate)" if job.is_urgent else "Flexible (Scheduled)"
        if job.is_flexible and start > job.arrival_slot:
            category = "Flexible (Shifted)"
        rows.append(
            {
                "job_id": job.job_id,
                "workload_type": job.workload_type.value.replace("_", " ").title(),
                "category": category,
                "arrival_slot": job.arrival_slot,
                "start_slot": start,
                "end_slot": end,
                "duration_slots": job.duration_slots,
                "deadline_slot": job.deadline_slot,
                "wait_slots": start - job.arrival_slot,
                "gpus": job.compute.gpu_count,
            }
        )
    return pd.DataFrame(rows)


def export_history_csv(entries: Sequence[SimulationHistoryEntry]) -> str:
    """Serialize simulation history entries to CSV string."""
    if not entries:
        return ""
    rows = [
        {
            "run_id": e.run_id,
            "timestamp_utc": e.timestamp_utc,
            "scheduler_mode": e.scheduler_mode,
            "workload_count": e.workload_count,
            "status": e.status,
            "completed_jobs": e.completed_jobs,
            "rejected_jobs": e.rejected_jobs,
            "missed_deadlines": e.missed_deadlines,
            "energy_kwh": e.energy_kwh,
            "carbon_kg": e.carbon_kg,
            "water_liters": e.water_liters,
            "cost": e.cost,
            "avg_gpu_util_pct": e.avg_gpu_util_pct,
            "seed": e.seed,
            "is_synthetic": e.is_synthetic,
        }
        for e in entries
    ]
    return pd.DataFrame(rows).to_csv(index=False)


def export_run_report_csv(entry: SimulationHistoryEntry) -> str:
    """Serialize a single simulation history entry (and comparison rows if present) to CSV."""
    if entry.comparison_rows:
        df = pd.DataFrame(entry.comparison_rows)
        df.insert(0, "run_id", entry.run_id)
        df.insert(1, "timestamp_utc", entry.timestamp_utc)
        return df.to_csv(index=False)
    return export_history_csv([entry])
