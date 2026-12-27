"""Shared scheduling utilities for capacity checking and structured decision logs."""

from __future__ import annotations

from typing import List, Optional, Sequence

from pydantic import BaseModel, Field

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.simulation.models import CapacityCheckResult, ResourceCapacity, SlotState
from ecosync.workloads.models import WorkloadJob


class JobScheduleRecord(BaseModel):
    """Structured scheduling outcome for a single job."""

    job_id: str
    scheduled: bool
    arrival_slot: int
    deadline_slot: int
    duration_slots: int
    start_slot: Optional[int] = None
    completion_slot: Optional[int] = None
    waiting_slots: Optional[int] = None
    missed_deadline: bool = False
    rejection_reason: Optional[str] = None


def init_slot_states(
    environment: EnvironmentSeries, sim_config: SimulationConfig
) -> List[SlotState]:
    """Create fresh SlotState objects for a scheduling pass."""
    if environment.num_slots < sim_config.num_slots:
        raise ValueError(
            f"EnvironmentSeries has {environment.num_slots} slots, but simulation "
            f"requires at least {sim_config.num_slots} slots."
        )
    return [
        SlotState(slot_index=idx, environment=environment.get_slot(idx))
        for idx in range(sim_config.num_slots)
    ]


def check_window_feasibility(
    job: WorkloadJob,
    start_slot: int,
    slot_states: Sequence[SlotState],
    capacity: ResourceCapacity,
    num_slots: int,
    enforce_deadlines: bool = True,
) -> CapacityCheckResult:
    """Check timing, deadline, power, and compute feasibility for [start_slot, end_slot)."""
    if start_slot < job.arrival_slot:
        return CapacityCheckResult(
            feasible=False,
            reason=f"start_slot ({start_slot}) < arrival_slot ({job.arrival_slot})",
        )

    end_slot = start_slot + job.duration_slots
    if end_slot > num_slots:
        return CapacityCheckResult(
            feasible=False,
            reason=f"exceeds_simulation_horizon: end_slot ({end_slot}) > num_slots ({num_slots})",
        )

    if enforce_deadlines and end_slot > job.deadline_slot:
        return CapacityCheckResult(
            feasible=False,
            reason=f"deadline_missed: end_slot ({end_slot}) > deadline_slot ({job.deadline_slot})",
        )

    for idx in range(start_slot, end_slot):
        check = capacity.check_availability(job, slot_states[idx])
        if not check.feasible:
            return check

    return CapacityCheckResult(feasible=True, reason=None)


def reserve_window(
    job: WorkloadJob, start_slot: int, slot_states: Sequence[SlotState]
) -> None:
    """Reserve capacity for `job` across [start_slot, start_slot + job.duration_slots)."""
    for idx in range(start_slot, start_slot + job.duration_slots):
        slot_states[idx].allocate(job)
