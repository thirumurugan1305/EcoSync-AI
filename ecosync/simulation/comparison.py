"""Fair scheduler comparison harness for EcoSync AI (M2).

Runs multiple schedulers against identical workloads, environmental series,
hardware capacities, power caps, and simulation configurations.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, Optional, Sequence

import pandas as pd
from pydantic import BaseModel, Field

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.simulation.engine import SimulationEngine
from ecosync.simulation.models import SimulationResult
from ecosync.sustainability.calculator import DefaultSustainabilityEvaluator
from ecosync.workloads.models import WorkloadJob

if TYPE_CHECKING:
    from ecosync.scheduling.base import BaseScheduler


class SchedulerComparisonMetrics(BaseModel):
    """Structured comparison metrics for a single scheduler run."""

    scheduler_name: str
    total_energy_kwh: float = Field(ge=0.0)
    total_carbon_kg: float = Field(ge=0.0)
    total_cooling_water_liters: float = Field(ge=0.0)
    total_electricity_cost: float = Field(ge=0.0)
    average_power_kw: float = Field(ge=0.0)
    peak_power_kw: float = Field(ge=0.0)
    avg_gpu_utilization_pct: float = Field(ge=0.0, le=100.0)
    avg_cpu_utilization_pct: float = Field(ge=0.0, le=100.0)
    compute_efficiency_pct: float = Field(ge=0.0, le=100.0)
    total_jobs: int = Field(ge=0)
    completed_jobs: int = Field(ge=0)
    missed_deadlines: int = Field(ge=0)
    rejected_jobs: int = Field(ge=0)
    average_waiting_slots: float = Field(ge=0.0)
    average_completion_slot: float = Field(ge=0.0)
    is_synthetic: bool = Field(default=True)


class ComparisonReport(BaseModel):
    """Side-by-side comparison across schedulers on identical inputs."""

    metrics: Dict[str, SchedulerComparisonMetrics]
    simulation_results: Dict[str, SimulationResult]

    def to_dataframe(self) -> pd.DataFrame:
        """Return a DataFrame comparing all schedulers across metrics."""
        rows = [m.model_dump() for m in self.metrics.values()]
        return pd.DataFrame(rows)


def compare_schedulers(
    jobs: Sequence[WorkloadJob],
    environment: EnvironmentSeries,
    sim_config: SimulationConfig,
    schedulers: Sequence[BaseScheduler],
    evaluator: Optional[DefaultSustainabilityEvaluator] = None,
) -> ComparisonReport:
    """Execute and compare all provided schedulers on identical inputs."""
    if not schedulers:
        raise ValueError("At least one scheduler must be provided for comparison.")

    eval_impl = evaluator or DefaultSustainabilityEvaluator()
    engine = SimulationEngine(config=sim_config)

    metrics_map: Dict[str, SchedulerComparisonMetrics] = {}
    results_map: Dict[str, SimulationResult] = {}

    for scheduler in schedulers:
        sim_result = engine.run(jobs=jobs, environment=environment, scheduler=scheduler)
        report = eval_impl.evaluate_detailed(sim_result)

        metrics_map[scheduler.name] = SchedulerComparisonMetrics(
            scheduler_name=scheduler.name,
            total_energy_kwh=report.dimensions.electricity_kwh,
            total_carbon_kg=report.dimensions.carbon_emissions_kg,
            total_cooling_water_liters=report.dimensions.cooling_water_liters,
            total_electricity_cost=report.dimensions.operational_cost,
            average_power_kw=report.average_power_kw,
            peak_power_kw=report.peak_power_kw,
            avg_gpu_utilization_pct=report.avg_gpu_utilization_pct,
            avg_cpu_utilization_pct=report.avg_cpu_utilization_pct,
            compute_efficiency_pct=report.dimensions.compute_efficiency_pct,
            total_jobs=len(sim_result.jobs),
            completed_jobs=len(sim_result.completed_jobs),
            missed_deadlines=len(sim_result.missed_deadline_jobs),
            rejected_jobs=len(sim_result.rejected_jobs),
            average_waiting_slots=sim_result.average_waiting_slots,
            average_completion_slot=sim_result.average_completion_slot,
            is_synthetic=report.is_synthetic,
        )
        results_map[scheduler.name] = sim_result

    return ComparisonReport(metrics=metrics_map, simulation_results=results_map)
