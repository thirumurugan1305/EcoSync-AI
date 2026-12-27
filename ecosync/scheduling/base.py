"""Abstract scheduler interface for M2 integration (FCFS and EcoSync).

NOTE: No multi-objective scheduling algorithm is implemented in M1.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Sequence

from ecosync.config.settings import SimulationConfig
from ecosync.environment.models import EnvironmentSeries
from ecosync.simulation.models import ResourceCapacity
from ecosync.workloads.models import WorkloadJob

# Mapping of job_id -> assigned start_slot
SchedulePlan = Dict[str, int]


class BaseScheduler(ABC):
    """Abstract base class for workload schedulers integrated in M2."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name of the scheduling strategy."""

    @abstractmethod
    def schedule(
        self,
        jobs: Sequence[WorkloadJob],
        environment: EnvironmentSeries,
        capacity: ResourceCapacity,
        sim_config: SimulationConfig,
    ) -> SchedulePlan:
        """Compute start-slot assignments for a batch of workloads."""
