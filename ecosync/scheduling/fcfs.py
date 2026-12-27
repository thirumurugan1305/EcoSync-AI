"""First-Come, First-Served (FCFS) baseline scheduler for EcoSync AI (M2)."""

from __future__ import annotations

from typing import Dict, List, Sequence

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.scheduling.base import BaseScheduler, SchedulePlan
from ecosync.scheduling.utils import (
    JobScheduleRecord,
    check_window_feasibility,
    init_slot_states,
    reserve_window,
)
from ecosync.simulation.models import ResourceCapacity
from ecosync.workloads.models import WorkloadJob


class FCFSScheduler(BaseScheduler):
    """Baseline First-Come, First-Served workload scheduler.

    Jobs are processed strictly in arrival order (tie-broken by job_id).
    Each job is placed at the earliest feasible time slot >= arrival_slot
    that satisfies GPU, CPU, memory, power, and deadline constraints.
    """

    def __init__(self, enforce_deadlines: bool = True) -> None:
        self.enforce_deadlines = enforce_deadlines
        self.last_records: List[JobScheduleRecord] = []

    @property
    def name(self) -> str:
        return "FCFS_Baseline"

    def schedule(
        self,
        jobs: Sequence[WorkloadJob],
        environment: EnvironmentSeries,
        capacity: ResourceCapacity,
        sim_config: SimulationConfig,
    ) -> SchedulePlan:
        slot_states = init_slot_states(environment, sim_config)
        ordered_jobs = sorted(jobs, key=lambda j: (j.arrival_slot, j.job_id))

        plan: SchedulePlan = {}
        records: List[JobScheduleRecord] = []

        for job in ordered_jobs:
            max_start = sim_config.num_slots - job.duration_slots
            if self.enforce_deadlines:
                max_start = min(max_start, job.deadline_slot - job.duration_slots)

            assigned_slot = None
            last_failure_reason = "no_feasible_slot_before_deadline"

            if job.arrival_slot > max_start:
                last_failure_reason = "insufficient_horizon_or_deadline_window"
            else:
                for candidate_slot in range(job.arrival_slot, max_start + 1):
                    check = check_window_feasibility(
                        job=job,
                        start_slot=candidate_slot,
                        slot_states=slot_states,
                        capacity=capacity,
                        num_slots=sim_config.num_slots,
                        enforce_deadlines=self.enforce_deadlines,
                    )
                    if check.feasible:
                        assigned_slot = candidate_slot
                        break
                    if check.reason:
                        last_failure_reason = check.reason

            if assigned_slot is not None:
                reserve_window(job, assigned_slot, slot_states)
                plan[job.job_id] = assigned_slot
                completion_slot = assigned_slot + job.duration_slots
                records.append(
                    JobScheduleRecord(
                        job_id=job.job_id,
                        scheduled=True,
                        arrival_slot=job.arrival_slot,
                        deadline_slot=job.deadline_slot,
                        duration_slots=job.duration_slots,
                        start_slot=assigned_slot,
                        completion_slot=completion_slot,
                        waiting_slots=assigned_slot - job.arrival_slot,
                        missed_deadline=completion_slot > job.deadline_slot,
                    )
                )
            else:
                records.append(
                    JobScheduleRecord(
                        job_id=job.job_id,
                        scheduled=False,
                        arrival_slot=job.arrival_slot,
                        deadline_slot=job.deadline_slot,
                        duration_slots=job.duration_slots,
                        missed_deadline=True,
                        rejection_reason=last_failure_reason,
                    )
                )

        self.last_records = records
        return plan
