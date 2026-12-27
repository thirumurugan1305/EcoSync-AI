"""Workload data models and urgent/flexible classification rules."""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


class WorkloadType(str, Enum):
    """Supported AI data-centre workload categories."""

    TRAINING = "training"
    INFERENCE = "inference"
    FINE_TUNING = "fine_tuning"
    DATA_PREPROCESSING = "data_preprocessing"
    BATCH_EVALUATION = "batch_evaluation"


class WorkloadPriority(str, Enum):
    """Operational priority levels for incoming workloads."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class WorkloadClass(str, Enum):
    """Scheduling flexibility classification."""

    URGENT = "urgent"
    FLEXIBLE = "flexible"


class WorkloadStatus(str, Enum):
    """Lifecycle status of a workload job in the simulation."""

    PENDING = "pending"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class ComputeRequirement(BaseModel):
    """Hardware compute resources requested by a workload."""

    gpu_count: int = Field(ge=0, description="Number of GPU accelerators required.")
    cpu_cores: int = Field(ge=1, description="Number of CPU cores required.")
    memory_gb: float = Field(gt=0.0, description="System memory (RAM) required in GB.")


def classify_workload(
    priority: WorkloadPriority,
    arrival_slot: int,
    duration_slots: int,
    deadline_slot: int,
) -> WorkloadClass:
    """Classify a workload as URGENT or FLEXIBLE.

    A workload is classified as URGENT if it has CRITICAL or HIGH priority,
    or if it has zero scheduling slack (deadline_slot - arrival_slot <= duration_slots).
    Otherwise, it is classified as FLEXIBLE and can be shifted within its slack window.
    """
    if duration_slots < 1:
        raise ValueError("duration_slots must be at least 1.")
    if arrival_slot < 0:
        raise ValueError("arrival_slot must be non-negative.")
    if deadline_slot < arrival_slot + duration_slots:
        raise ValueError(
            "deadline_slot must be at least arrival_slot + duration_slots."
        )

    slack_slots = deadline_slot - arrival_slot - duration_slots
    if priority in (WorkloadPriority.CRITICAL, WorkloadPriority.HIGH) or slack_slots == 0:
        return WorkloadClass.URGENT
    return WorkloadClass.FLEXIBLE


class WorkloadJob(BaseModel):
    """Validated data model representing a single AI data-centre workload job."""

    job_id: str = Field(min_length=1, description="Unique identifier for the job.")
    workload_type: WorkloadType
    priority: WorkloadPriority
    workload_class: Optional[WorkloadClass] = None
    arrival_slot: int = Field(ge=0, description="Zero-based arrival time slot index.")
    duration_slots: int = Field(ge=1, description="Estimated execution duration in slots.")
    power_kw: float = Field(gt=0.0, description="Estimated average power draw in kW.")
    estimated_energy_kwh: float = Field(
        gt=0.0, description="Estimated total energy requirement in kWh."
    )
    compute: ComputeRequirement
    deadline_slot: int = Field(ge=1, description="Latest acceptable completion slot (exclusive).")
    status: WorkloadStatus = Field(default=WorkloadStatus.PENDING)
    assigned_start_slot: Optional[int] = Field(default=None, ge=0)
    is_synthetic: bool = Field(
        default=True,
        description="Explicit marker distinguishing synthetic workloads from real datasets.",
    )

    @field_validator("job_id")
    @classmethod
    def _strip_and_validate_job_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("job_id cannot be empty or whitespace.")
        return cleaned

    @model_validator(mode="after")
    def _validate_timing_and_classification(self) -> "WorkloadJob":
        if self.deadline_slot < self.arrival_slot + self.duration_slots:
            raise ValueError(
                f"Job '{self.job_id}': deadline_slot ({self.deadline_slot}) must be >= "
                f"arrival_slot ({self.arrival_slot}) + duration_slots ({self.duration_slots})."
            )

        if self.assigned_start_slot is not None and self.assigned_start_slot < self.arrival_slot:
            raise ValueError(
                f"Job '{self.job_id}': assigned_start_slot ({self.assigned_start_slot}) "
                f"cannot be earlier than arrival_slot ({self.arrival_slot})."
            )

        if self.workload_class is None:
            self.workload_class = classify_workload(
                priority=self.priority,
                arrival_slot=self.arrival_slot,
                duration_slots=self.duration_slots,
                deadline_slot=self.deadline_slot,
            )
        return self

    @property
    def slack_slots(self) -> int:
        """Maximum number of slots this job can be delayed without missing its deadline."""
        return self.deadline_slot - self.arrival_slot - self.duration_slots

    @property
    def is_urgent(self) -> bool:
        """Return True if the job is classified as URGENT."""
        return self.workload_class == WorkloadClass.URGENT

    @property
    def is_flexible(self) -> bool:
        """Return True if the job is classified as FLEXIBLE."""
        return self.workload_class == WorkloadClass.FLEXIBLE
