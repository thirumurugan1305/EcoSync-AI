"""Time-slot-based simulation engine for EcoSync AI (M1 Foundation).

Supports configurable simulation duration, time-slot intervals, workload
arrivals, environmental conditions per slot, and power/compute capacity checks.
Prepared for M2 scheduler integration via BaseScheduler.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Sequence

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.simulation.models import (
    CapacityCheckResult,
    ResourceCapacity,
    SimulationResult,
    SlotState,
)
from ecosync.workloads.models import WorkloadJob, WorkloadStatus

if TYPE_CHECKING:
    from ecosync.scheduling.base import BaseScheduler


class SimulationEngine:
    """Executes time-slot-based data-centre workload simulations."""

    def __init__(self, config: Optional[SimulationConfig] = None) -> None:
        self.config = config or SimulationConfig()
        self.capacity = ResourceCapacity.from_simulation_config(self.config)

    def validate_inputs(
        self, jobs: Sequence[WorkloadJob], environment: EnvironmentSeries
    ) -> None:
        """Validate that environment horizon and job IDs are compatible with config."""
        if environment.num_slots < self.config.num_slots:
            raise ValueError(
                f"EnvironmentSeries has {environment.num_slots} slots, but simulation "
                f"requires at least {self.config.num_slots} slots."
            )

        seen_ids = set()
        for job in jobs:
            if job.job_id in seen_ids:
                raise ValueError(f"Duplicate job_id detected: '{job.job_id}'.")
            seen_ids.add(job.job_id)

    def check_job_window_feasibility(
        self,
        job: WorkloadJob,
        start_slot: int,
        slot_states: Sequence[SlotState],
    ) -> CapacityCheckResult:
        """Check horizon, timing, power, and compute feasibility for [start_slot, end_slot)."""
        if start_slot < job.arrival_slot:
            return CapacityCheckResult(
                feasible=False,
                reason=f"start_slot ({start_slot}) is before arrival_slot ({job.arrival_slot})",
            )

        end_slot = start_slot + job.duration_slots
        if end_slot > self.config.num_slots:
            return CapacityCheckResult(
                feasible=False,
                reason=(
                    f"exceeds_simulation_horizon: end_slot ({end_slot}) > "
                    f"num_slots ({self.config.num_slots})"
                ),
            )

        for slot_idx in range(start_slot, end_slot):
            check = self.capacity.check_availability(job, slot_states[slot_idx])
            if not check.feasible:
                return check

        return CapacityCheckResult(feasible=True, reason=None)

    def run(
        self,
        jobs: Sequence[WorkloadJob],
        environment: EnvironmentSeries,
        scheduler: Optional["BaseScheduler"] = None,
    ) -> SimulationResult:
        """Run the time-slot simulation.

        In M1 (when `scheduler` is None), each arriving job is checked for
        immediate resource availability at its `arrival_slot` without
        multi-objective optimization. In M2, `scheduler` provides start slots.
        """
        self.validate_inputs(jobs, environment)

        # Deep-copy jobs so repeated simulation runs do not mutate caller objects
        sim_jobs: List[WorkloadJob] = [job.model_copy(deep=True) for job in jobs]
        slot_states: List[SlotState] = [
            SlotState(slot_index=idx, environment=environment.get_slot(idx))
            for idx in range(self.config.num_slots)
        ]

        # Record workload arrivals per slot
        for job in sim_jobs:
            if 0 <= job.arrival_slot < self.config.num_slots:
                slot_states[job.arrival_slot].arrived_job_ids.append(job.job_id)

        schedule_plan: Dict[str, int]
        scheduler_name: str
        if scheduler is not None:
            scheduler_name = scheduler.name
            schedule_plan = scheduler.schedule(
                jobs=sim_jobs,
                environment=environment,
                capacity=self.capacity,
                sim_config=self.config,
            )
        else:
            scheduler_name = "M1_DirectArrivalCheck"
            schedule_plan = {job.job_id: job.arrival_slot for job in sim_jobs}

        rejection_reasons: Dict[str, str] = {}
        for job in sim_jobs:
            if job.arrival_slot >= self.config.num_slots:
                job.status = WorkloadStatus.REJECTED
                rejection_reasons[job.job_id] = "arrived_after_simulation_horizon"
                continue

            if job.job_id not in schedule_plan:
                job.status = WorkloadStatus.REJECTED
                rejection_reasons[job.job_id] = "not_scheduled"
                continue

            start_slot = schedule_plan[job.job_id]
            feasibility = self.check_job_window_feasibility(job, start_slot, slot_states)
            if not feasibility.feasible:
                job.status = WorkloadStatus.REJECTED
                rejection_reasons[job.job_id] = feasibility.reason or "capacity_unavailable"
                continue

            for slot_idx in range(start_slot, start_slot + job.duration_slots):
                slot_states[slot_idx].allocate(job)

            job.assigned_start_slot = start_slot
            job.status = WorkloadStatus.COMPLETED

        return SimulationResult(
            scheduler_name=scheduler_name,
            simulation_config=self.config,
            capacity=self.capacity,
            slot_states=slot_states,
            jobs=sim_jobs,
            rejection_reasons=rejection_reasons,
        )
