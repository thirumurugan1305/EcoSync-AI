"""Unit tests for the time-slot simulation engine and capacity validation."""

import pytest

from ecosync.config.settings import SimulationConfig
from ecosync.environment import SyntheticEnvironmentGenerator
from ecosync.simulation import SimulationEngine
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadGenerator,
    WorkloadJob,
    WorkloadPriority,
    WorkloadStatus,
    WorkloadType,
)


def _make_job(
    job_id: str,
    arrival_slot: int = 0,
    duration_slots: int = 2,
    power_kw: float = 10.0,
    gpu_count: int = 2,
    cpu_cores: int = 8,
    memory_gb: float = 32.0,
) -> WorkloadJob:
    return WorkloadJob(
        job_id=job_id,
        workload_type=WorkloadType.TRAINING,
        priority=WorkloadPriority.HIGH,
        arrival_slot=arrival_slot,
        duration_slots=duration_slots,
        power_kw=power_kw,
        estimated_energy_kwh=power_kw * duration_slots,
        compute=ComputeRequirement(
            gpu_count=gpu_count,
            cpu_cores=cpu_cores,
            memory_gb=memory_gb,
        ),
        deadline_slot=arrival_slot + duration_slots + 2,
    )


def test_simulation_execution_end_to_end() -> None:
    """SimulationEngine executes a synthetic batch and tracks slot state."""
    sim_cfg = SimulationConfig(
        num_slots=24,
        slot_duration_minutes=60,
        max_power_kw=200.0,
        total_gpus=32,
        total_cpu_cores=256,
        total_memory_gb=1024.0,
        seed=42,
    )
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = WorkloadGenerator(simulation_config=sim_cfg).generate(num_jobs=10)

    engine = SimulationEngine(config=sim_cfg)
    result = engine.run(jobs=jobs, environment=env)

    assert result.scheduler_name == "M1_DirectArrivalCheck"
    assert len(result.slot_states) == 24
    assert len(result.jobs) == 10
    assert len(result.completed_jobs) + len(result.rejected_jobs) == 10
    assert result.peak_power_kw <= sim_cfg.max_power_kw


def test_power_capacity_validation_rejects_excess_power() -> None:
    """Jobs exceeding remaining facility power capacity are rejected."""
    sim_cfg = SimulationConfig(
        num_slots=6,
        max_power_kw=50.0,
        total_gpus=16,
        total_cpu_cores=128,
        total_memory_gb=512.0,
    )
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = [
        _make_job("JOB-OK", arrival_slot=0, duration_slots=2, power_kw=40.0, gpu_count=2),
        _make_job("JOB-OVER-PWR", arrival_slot=0, duration_slots=2, power_kw=15.0, gpu_count=2),
    ]

    result = SimulationEngine(config=sim_cfg).run(jobs=jobs, environment=env)
    status_by_id = {j.job_id: j.status for j in result.jobs}

    assert status_by_id["JOB-OK"] == WorkloadStatus.COMPLETED
    assert status_by_id["JOB-OVER-PWR"] == WorkloadStatus.REJECTED
    assert "power_capacity_exceeded" in result.rejection_reasons["JOB-OVER-PWR"]


def test_computing_capacity_validation_rejects_excess_gpus_cpu_memory() -> None:
    """Jobs exceeding GPU, CPU, or memory limits are rejected with clear reasons."""
    sim_cfg = SimulationConfig(
        num_slots=6,
        max_power_kw=500.0,
        total_gpus=4,
        total_cpu_cores=16,
        total_memory_gb=64.0,
    )
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = [
        _make_job(
            "JOB-BASE",
            arrival_slot=0,
            duration_slots=2,
            power_kw=10.0,
            gpu_count=2,
            cpu_cores=8,
            memory_gb=32.0,
        ),
        _make_job(
            "JOB-OVER-GPU",
            arrival_slot=0,
            duration_slots=2,
            power_kw=5.0,
            gpu_count=3,
            cpu_cores=4,
            memory_gb=16.0,
        ),
        _make_job(
            "JOB-OVER-CPU",
            arrival_slot=0,
            duration_slots=2,
            power_kw=5.0,
            gpu_count=1,
            cpu_cores=12,
            memory_gb=16.0,
        ),
        _make_job(
            "JOB-OVER-MEM",
            arrival_slot=0,
            duration_slots=2,
            power_kw=5.0,
            gpu_count=1,
            cpu_cores=4,
            memory_gb=48.0,
        ),
    ]

    result = SimulationEngine(config=sim_cfg).run(jobs=jobs, environment=env)
    status_by_id = {j.job_id: j.status for j in result.jobs}

    assert status_by_id["JOB-BASE"] == WorkloadStatus.COMPLETED
    assert status_by_id["JOB-OVER-GPU"] == WorkloadStatus.REJECTED
    assert "gpu_capacity_exceeded" in result.rejection_reasons["JOB-OVER-GPU"]
    assert status_by_id["JOB-OVER-CPU"] == WorkloadStatus.REJECTED
    assert "cpu_capacity_exceeded" in result.rejection_reasons["JOB-OVER-CPU"]
    assert status_by_id["JOB-OVER-MEM"] == WorkloadStatus.REJECTED
    assert "memory_capacity_exceeded" in result.rejection_reasons["JOB-OVER-MEM"]


def test_simulation_invalid_inputs_raise_errors() -> None:
    """Short environment horizon or duplicate job IDs raise ValueError."""
    sim_cfg = SimulationConfig(num_slots=10)
    short_env_cfg = SimulationConfig(num_slots=4)
    short_env = SyntheticEnvironmentGenerator(simulation_config=short_env_cfg).generate()

    engine = SimulationEngine(config=sim_cfg)
    with pytest.raises(ValueError, match="slots"):
        engine.run(jobs=[], environment=short_env)

    full_env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    dup_jobs = [_make_job("DUP-1"), _make_job("DUP-1")]
    with pytest.raises(ValueError, match="Duplicate job_id"):
        engine.run(jobs=dup_jobs, environment=full_env)
