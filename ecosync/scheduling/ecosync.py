"""EcoSync AI multi-objective sustainability-aware scheduler (M2).

Uses a transparent, configurable, min-max normalized multi-objective heuristic:
    Score(t) = wC * CarbonScore(t)
             + wW * WaterScore(t)
             + wP * PowerScore(t)
             + wE * EnergyCostScore(t)
             - wU * ComputeEfficiencyScore(t)
             + wA * WaitRatio(t)

Lower scores indicate more favourable execution windows; the scheduler minimises
the combined score. `starvation_aging_weight * wait_ratio` acts as a per-job
waiting/deferral penalty that discourages unnecessary future-slot deferral (it
does not alter inter-job dispatch priority). Deadline enforcement prevents
scheduling past a job's deadline, but does not guarantee completion if feasible
capacity is unavailable.
Urgent workloads are scheduled immediately without sustainability-based delays.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

import numpy as np

from ecosync.config.settings import SchedulerConfig, SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.scheduling.base import BaseScheduler, SchedulePlan
from ecosync.scheduling.utils import (
    JobScheduleRecord,
    check_window_feasibility,
    init_slot_states,
    reserve_window,
)
from ecosync.simulation.models import ResourceCapacity, SlotState
from ecosync.workloads.models import WorkloadJob, WorkloadPriority

_PRIORITY_ORDER: Dict[WorkloadPriority, int] = {
    WorkloadPriority.CRITICAL: 0,
    WorkloadPriority.HIGH: 1,
    WorkloadPriority.MEDIUM: 2,
    WorkloadPriority.LOW: 3,
}


def _min_max_normalize(values: np.ndarray) -> np.ndarray:
    """Normalize a 1D array to [0.0, 1.0], returning zeros when constant."""
    if values.size == 0:
        return values
    v_min = float(np.min(values))
    v_max = float(np.max(values))
    span = v_max - v_min
    if span <= 1e-12:
        return np.zeros_like(values, dtype=np.float64)
    return (values - v_min) / span


class EcoSyncScheduler(BaseScheduler):
    """Multi-objective sustainability-aware workload scheduler."""

    def __init__(self, config: Optional[SchedulerConfig] = None) -> None:
        self.config = config or SchedulerConfig()
        self.last_records: List[JobScheduleRecord] = []

    @property
    def name(self) -> str:
        return "EcoSync_MultiObjective"

    def _compute_normalized_series(
        self, environment: EnvironmentSeries, num_slots: int
    ) -> Dict[str, np.ndarray]:
        """Precompute min-max normalized environmental series over the horizon."""
        slots = [environment.get_slot(i) for i in range(num_slots)]
        carbon = np.array(
            [s.grid_carbon_intensity_gco2_per_kwh for s in slots], dtype=np.float64
        )
        water = np.array(
            [s.cooling_water_factor_l_per_kwh for s in slots], dtype=np.float64
        )
        cost = np.array(
            [s.electricity_price_per_kwh for s in slots], dtype=np.float64
        )
        return {
            "carbon": _min_max_normalize(carbon),
            "water": _min_max_normalize(water),
            "cost": _min_max_normalize(cost),
        }

    def score_candidate_slot(
        self,
        job: WorkloadJob,
        start_slot: int,
        slot_states: Sequence[SlotState],
        capacity: ResourceCapacity,
        norm_series: Dict[str, np.ndarray],
    ) -> float:
        """Compute normalized multi-objective score for placing `job` at `start_slot`.

        Lower score is better.
        """
        end_slot = start_slot + job.duration_slots
        carbon_score = float(np.mean(norm_series["carbon"][start_slot:end_slot]))
        water_score = float(np.mean(norm_series["water"][start_slot:end_slot]))
        cost_score = float(np.mean(norm_series["cost"][start_slot:end_slot]))

        power_ratios: List[float] = []
        efficiency_ratios: List[float] = []
        for idx in range(start_slot, end_slot):
            slot = slot_states[idx]
            proj_power = (slot.used_power_kw + job.power_kw) / capacity.max_power_kw
            power_ratios.append(min(1.0, proj_power))

            proj_cpu = (slot.used_cpu_cores + job.compute.cpu_cores) / capacity.total_cpu_cores
            if capacity.total_gpus > 0:
                proj_gpu = (slot.used_gpus + job.compute.gpu_count) / capacity.total_gpus
                eff = 0.7 * proj_gpu + 0.3 * proj_cpu
            else:
                eff = proj_cpu
            efficiency_ratios.append(min(1.0, eff))

        power_score = float(np.mean(power_ratios))
        efficiency_score = float(np.mean(efficiency_ratios))

        total_w = (
            self.config.carbon_weight
            + self.config.water_weight
            + self.config.power_weight
            + self.config.cost_weight
            + self.config.efficiency_weight
        )
        w_c = self.config.carbon_weight / total_w
        w_w = self.config.water_weight / total_w
        w_p = self.config.power_weight / total_w
        w_e = self.config.cost_weight / total_w
        w_u = self.config.efficiency_weight / total_w

        wait_slots = start_slot - job.arrival_slot
        wait_ratio = wait_slots / max(1, job.slack_slots)

        return (
            w_c * carbon_score
            + w_w * water_score
            + w_p * power_score
            + w_e * cost_score
            - w_u * efficiency_score
            + self.config.starvation_aging_weight * wait_ratio
        )

    def schedule(
        self,
        jobs: Sequence[WorkloadJob],
        environment: EnvironmentSeries,
        capacity: ResourceCapacity,
        sim_config: SimulationConfig,
    ) -> SchedulePlan:
        slot_states = init_slot_states(environment, sim_config)
        norm_series = self._compute_normalized_series(environment, sim_config.num_slots)

        urgent_jobs = sorted(
            (j for j in jobs if j.is_urgent),
            key=lambda j: (j.arrival_slot, _PRIORITY_ORDER[j.priority], j.job_id),
        )
        # Earliest-deadline + tightest-slack ordering schedules tighter-deadline flexible jobs first
        flexible_jobs = sorted(
            (j for j in jobs if j.is_flexible),
            key=lambda j: (j.deadline_slot, j.slack_slots, j.arrival_slot, j.job_id),
        )

        plan: SchedulePlan = {}
        records: List[JobScheduleRecord] = []

        # Pass 1: Schedule urgent workloads immediately at earliest feasible slot
        for job in urgent_jobs:
            max_start = sim_config.num_slots - job.duration_slots
            if self.config.enforce_deadlines:
                max_start = min(max_start, job.deadline_slot - job.duration_slots)

            assigned_slot: Optional[int] = None
            last_reason = "no_feasible_slot_before_deadline"

            if job.arrival_slot > max_start:
                last_reason = "insufficient_horizon_or_deadline_window"
            else:
                for candidate in range(job.arrival_slot, max_start + 1):
                    check = check_window_feasibility(
                        job=job,
                        start_slot=candidate,
                        slot_states=slot_states,
                        capacity=capacity,
                        num_slots=sim_config.num_slots,
                        enforce_deadlines=self.config.enforce_deadlines,
                    )
                    if check.feasible:
                        assigned_slot = candidate
                        break
                    if check.reason:
                        last_reason = check.reason

            self._finalize_job(job, assigned_slot, last_reason, slot_states, plan, records)

        # Pass 2: Shift flexible workloads to lowest-score feasible slots within deadline
        for job in flexible_jobs:
            max_start = sim_config.num_slots - job.duration_slots
            if self.config.enforce_deadlines:
                max_start = min(max_start, job.deadline_slot - job.duration_slots)

            best_slot: Optional[int] = None
            best_score = float("inf")
            last_reason = "no_feasible_slot_before_deadline"

            if job.arrival_slot > max_start:
                last_reason = "insufficient_horizon_or_deadline_window"
            else:
                for candidate in range(job.arrival_slot, max_start + 1):
                    check = check_window_feasibility(
                        job=job,
                        start_slot=candidate,
                        slot_states=slot_states,
                        capacity=capacity,
                        num_slots=sim_config.num_slots,
                        enforce_deadlines=self.config.enforce_deadlines,
                    )
                    if not check.feasible:
                        if check.reason:
                            last_reason = check.reason
                        continue

                    score = self.score_candidate_slot(
                        job=job,
                        start_slot=candidate,
                        slot_states=slot_states,
                        capacity=capacity,
                        norm_series=norm_series,
                    )
                    if score < best_score - 1e-12:
                        best_score = score
                        best_slot = candidate

            self._finalize_job(job, best_slot, last_reason, slot_states, plan, records)

        self.last_records = records
        return plan

    @staticmethod
    def _finalize_job(
        job: WorkloadJob,
        assigned_slot: Optional[int],
        failure_reason: str,
        slot_states: Sequence[SlotState],
        plan: SchedulePlan,
        records: List[JobScheduleRecord],
    ) -> None:
        """Record scheduling outcome and reserve slot resources if feasible."""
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
                    rejection_reason=failure_reason,
                )
            )
