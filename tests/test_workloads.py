"""Unit tests for workload models, classification, generation, and validation."""

import pytest
from pydantic import ValidationError

from ecosync.config.settings import SimulationConfig, WorkloadGenConfig
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadClass,
    WorkloadGenerator,
    WorkloadJob,
    WorkloadPriority,
    WorkloadStatus,
    WorkloadType,
    classify_workload,
)


def test_workload_generation_reproducible_and_synthetic() -> None:
    """WorkloadGenerator produces reproducible, explicitly synthetic jobs."""
    sim_cfg = SimulationConfig(num_slots=24, seed=123)
    wl_cfg = WorkloadGenConfig(num_jobs=15, urgent_ratio=0.4)

    gen_a = WorkloadGenerator(workload_config=wl_cfg, simulation_config=sim_cfg)
    gen_b = WorkloadGenerator(workload_config=wl_cfg, simulation_config=sim_cfg)

    jobs_a = gen_a.generate()
    jobs_b = gen_b.generate()

    assert len(jobs_a) == 15
    assert jobs_a == jobs_b
    assert all(job.is_synthetic is True for job in jobs_a)
    assert all(job.status == WorkloadStatus.PENDING for job in jobs_a)
    assert len({job.job_id for job in jobs_a}) == 15


def test_job_classification_urgent_and_flexible() -> None:
    """Critical/high priority or zero-slack jobs are URGENT; others are FLEXIBLE."""
    assert (
        classify_workload(
            priority=WorkloadPriority.CRITICAL,
            arrival_slot=0,
            duration_slots=2,
            deadline_slot=10,
        )
        == WorkloadClass.URGENT
    )
    assert (
        classify_workload(
            priority=WorkloadPriority.HIGH,
            arrival_slot=2,
            duration_slots=3,
            deadline_slot=12,
        )
        == WorkloadClass.URGENT
    )
    # Low priority with zero slack must still be URGENT
    assert (
        classify_workload(
            priority=WorkloadPriority.LOW,
            arrival_slot=4,
            duration_slots=2,
            deadline_slot=6,
        )
        == WorkloadClass.URGENT
    )
    # Medium/Low priority with positive slack is FLEXIBLE
    assert (
        classify_workload(
            priority=WorkloadPriority.MEDIUM,
            arrival_slot=1,
            duration_slots=3,
            deadline_slot=8,
        )
        == WorkloadClass.FLEXIBLE
    )


def test_workload_data_validation_and_properties() -> None:
    """Valid WorkloadJob computes slack and auto-classifies correctly."""
    job = WorkloadJob(
        job_id="JOB-TEST-01",
        workload_type=WorkloadType.TRAINING,
        priority=WorkloadPriority.MEDIUM,
        arrival_slot=2,
        duration_slots=4,
        power_kw=3.6,
        estimated_energy_kwh=14.4,
        compute=ComputeRequirement(gpu_count=4, cpu_cores=32, memory_gb=128.0),
        deadline_slot=10,
    )

    assert job.workload_class == WorkloadClass.FLEXIBLE
    assert job.is_flexible is True
    assert job.is_urgent is False
    assert job.slack_slots == 4


def test_workload_invalid_inputs_raise_validation_error() -> None:
    """Invalid job_id, negative arrival, or infeasible deadline raise errors."""
    # Empty job_id
    with pytest.raises(ValidationError):
        WorkloadJob(
            job_id="   ",
            workload_type=WorkloadType.INFERENCE,
            priority=WorkloadPriority.HIGH,
            arrival_slot=0,
            duration_slots=1,
            power_kw=1.0,
            estimated_energy_kwh=1.0,
            compute=ComputeRequirement(gpu_count=1, cpu_cores=4, memory_gb=16.0),
            deadline_slot=1,
        )

    # Deadline earlier than arrival + duration
    with pytest.raises(ValidationError):
        WorkloadJob(
            job_id="JOB-BAD-DEADLINE",
            workload_type=WorkloadType.INFERENCE,
            priority=WorkloadPriority.LOW,
            arrival_slot=5,
            duration_slots=4,
            power_kw=2.0,
            estimated_energy_kwh=8.0,
            compute=ComputeRequirement(gpu_count=2, cpu_cores=8, memory_gb=32.0),
            deadline_slot=7,
        )

    # Negative num_jobs in generator
    gen = WorkloadGenerator()
    with pytest.raises(ValueError):
        gen.generate(num_jobs=-5)
