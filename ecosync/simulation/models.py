"""Data models for data-centre capacity, slot state, and simulation output."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import TimeSlotEnvironment
from ecosync.workloads.models import WorkloadJob, WorkloadStatus


class CapacityCheckResult(BaseModel):
    """Result of a power and compute resource availability check."""

    feasible: bool
    reason: Optional[str] = None


class ResourceCapacity(BaseModel):
    """Configured power and compute resource limits of the simulated data centre."""

    max_power_kw: float = Field(gt=0.0)
    total_gpus: int = Field(ge=0)
    total_cpu_cores: int = Field(ge=1)
    total_memory_gb: float = Field(gt=0.0)

    @classmethod
    def from_simulation_config(cls, config: SimulationConfig) -> "ResourceCapacity":
        """Build ResourceCapacity from a SimulationConfig instance."""
        return cls(
            max_power_kw=config.max_power_kw,
            total_gpus=config.total_gpus,
            total_cpu_cores=config.total_cpu_cores,
            total_memory_gb=config.total_memory_gb,
        )

    def check_availability(
        self, job: WorkloadJob, slot_state: "SlotState"
    ) -> CapacityCheckResult:
        """Check whether `job` fits within remaining power and compute capacity."""
        if slot_state.used_power_kw + job.power_kw > self.max_power_kw + 1e-9:
            return CapacityCheckResult(
                feasible=False,
                reason=(
                    f"power_capacity_exceeded: required {job.power_kw} kW, "
                    f"available {self.max_power_kw - slot_state.used_power_kw:.3f} kW"
                ),
            )

        if slot_state.used_gpus + job.compute.gpu_count > self.total_gpus:
            return CapacityCheckResult(
                feasible=False,
                reason=(
                    f"gpu_capacity_exceeded: required {job.compute.gpu_count}, "
                    f"available {self.total_gpus - slot_state.used_gpus}"
                ),
            )

        if slot_state.used_cpu_cores + job.compute.cpu_cores > self.total_cpu_cores:
            return CapacityCheckResult(
                feasible=False,
                reason=(
                    f"cpu_capacity_exceeded: required {job.compute.cpu_cores}, "
                    f"available {self.total_cpu_cores - slot_state.used_cpu_cores}"
                ),
            )

        if slot_state.used_memory_gb + job.compute.memory_gb > self.total_memory_gb + 1e-9:
            return CapacityCheckResult(
                feasible=False,
                reason=(
                    f"memory_capacity_exceeded: required {job.compute.memory_gb} GB, "
                    f"available {self.total_memory_gb - slot_state.used_memory_gb:.2f} GB"
                ),
            )

        return CapacityCheckResult(feasible=True, reason=None)


class SlotState(BaseModel):
    """Resource utilization and environmental snapshot for a single time slot."""

    slot_index: int = Field(ge=0)
    environment: TimeSlotEnvironment
    used_power_kw: float = Field(default=0.0, ge=0.0)
    used_gpus: int = Field(default=0, ge=0)
    used_cpu_cores: int = Field(default=0, ge=0)
    used_memory_gb: float = Field(default=0.0, ge=0.0)
    arrived_job_ids: List[str] = Field(default_factory=list)
    active_job_ids: List[str] = Field(default_factory=list)

    def allocate(self, job: WorkloadJob) -> None:
        """Reserve resources for `job` in this time slot."""
        self.used_power_kw = round(self.used_power_kw + job.power_kw, 6)
        self.used_gpus += job.compute.gpu_count
        self.used_cpu_cores += job.compute.cpu_cores
        self.used_memory_gb = round(self.used_memory_gb + job.compute.memory_gb, 6)
        if job.job_id not in self.active_job_ids:
            self.active_job_ids.append(job.job_id)


class SimulationResult(BaseModel):
    """Structured output produced by SimulationEngine.run()."""

    scheduler_name: str
    simulation_config: SimulationConfig
    capacity: ResourceCapacity
    slot_states: List[SlotState]
    jobs: List[WorkloadJob]
    rejection_reasons: Dict[str, str] = Field(default_factory=dict)

    @property
    def completed_jobs(self) -> List[WorkloadJob]:
        """Return all jobs that completed within the simulation horizon."""
        return [j for j in self.jobs if j.status == WorkloadStatus.COMPLETED]

    @property
    def rejected_jobs(self) -> List[WorkloadJob]:
        """Return all jobs rejected due to capacity or horizon constraints."""
        return [j for j in self.jobs if j.status == WorkloadStatus.REJECTED]

    @property
    def peak_power_kw(self) -> float:
        """Return maximum power draw observed across all simulated slots."""
        if not self.slot_states:
            return 0.0
        return max(slot.used_power_kw for slot in self.slot_states)

    @property
    def average_gpu_utilization_pct(self) -> float:
        """Return mean GPU utilization percentage across all simulated slots."""
        if not self.slot_states or self.capacity.total_gpus == 0:
            return 0.0
        total_pct = sum(
            (slot.used_gpus / self.capacity.total_gpus) * 100.0
            for slot in self.slot_states
        )
        return round(total_pct / len(self.slot_states), 2)

    @property
    def missed_deadline_jobs(self) -> List[WorkloadJob]:
        """Return jobs that were rejected or finished past their deadline_slot."""
        missed: List[WorkloadJob] = []
        for job in self.jobs:
            if job.status == WorkloadStatus.REJECTED:
                missed.append(job)
            elif (
                job.assigned_start_slot is not None
                and (job.assigned_start_slot + job.duration_slots) > job.deadline_slot
            ):
                missed.append(job)
        return missed

    @property
    def average_waiting_slots(self) -> float:
        """Return mean waiting time (start_slot - arrival_slot) across completed jobs."""
        completed = [j for j in self.completed_jobs if j.assigned_start_slot is not None]
        if not completed:
            return 0.0
        total_wait = sum(
            j.assigned_start_slot - j.arrival_slot  # type: ignore[operator]
            for j in completed
        )
        return round(total_wait / len(completed), 3)

    @property
    def average_completion_slot(self) -> float:
        """Return mean completion slot (start_slot + duration_slots) across completed jobs."""
        completed = [j for j in self.completed_jobs if j.assigned_start_slot is not None]
        if not completed:
            return 0.0
        total_comp = sum(
            j.assigned_start_slot + j.duration_slots  # type: ignore[operator]
            for j in completed
        )
        return round(total_comp / len(completed), 3)
