"""Configurable synthetic workload generator for EcoSync AI.

All generated workloads are explicitly marked as synthetic (`is_synthetic=True`)
and do not represent actual measurements from Indian data centres.
"""

from __future__ import annotations

from typing import List, Optional

import numpy as np

from ecosync.config.settings import SimulationConfig, WorkloadGenConfig
from ecosync.workloads.models import (
    ComputeRequirement,
    WorkloadClass,
    WorkloadJob,
    WorkloadPriority,
    WorkloadStatus,
    WorkloadType,
    classify_workload,
)


class WorkloadGenerator:
    """Generates reproducible synthetic AI data-centre workload batches."""

    def __init__(
        self,
        workload_config: Optional[WorkloadGenConfig] = None,
        simulation_config: Optional[SimulationConfig] = None,
        seed: Optional[int] = None,
    ) -> None:
        self.workload_config = workload_config or WorkloadGenConfig()
        self.simulation_config = simulation_config or SimulationConfig()
        self.seed = seed if seed is not None else self.simulation_config.seed

    def generate(self, num_jobs: Optional[int] = None) -> List[WorkloadJob]:
        """Generate a reproducible list of synthetic WorkloadJob instances."""
        count = num_jobs if num_jobs is not None else self.workload_config.num_jobs
        if count < 0:
            raise ValueError("num_jobs must be non-negative.")
        if count == 0:
            return []

        rng = np.random.default_rng(self.seed)
        cfg = self.workload_config
        sim_cfg = self.simulation_config

        # Normalize workload type sampling weights
        type_names = list(cfg.type_weights.keys())
        raw_weights = np.array([cfg.type_weights[name] for name in type_names], dtype=float)
        probs = raw_weights / raw_weights.sum()

        jobs: List[WorkloadJob] = []
        max_arrival = min(cfg.default_arrival_window_slots, sim_cfg.num_slots - 1)
        min_dur, max_dur = cfg.duration_range_slots
        min_gpu, max_gpu = cfg.gpu_range
        min_slack, max_slack = cfg.flexible_slack_range_slots

        # Cap generated per-job GPUs to cluster capacity when cluster has GPUs
        effective_max_gpu = (
            min(max_gpu, sim_cfg.total_gpus) if sim_cfg.total_gpus > 0 else 0
        )
        effective_min_gpu = min(min_gpu, effective_max_gpu)

        for idx in range(1, count + 1):
            w_type_str = str(rng.choice(type_names, p=probs))
            w_type = WorkloadType(w_type_str)

            is_urgent_sample = bool(rng.random() < cfg.urgent_ratio)
            if is_urgent_sample:
                priority = (
                    WorkloadPriority.CRITICAL
                    if rng.random() < 0.4
                    else WorkloadPriority.HIGH
                )
            else:
                priority = (
                    WorkloadPriority.MEDIUM
                    if rng.random() < 0.65
                    else WorkloadPriority.LOW
                )

            arrival_slot = int(rng.integers(0, max_arrival + 1))
            max_feasible_dur = max(1, sim_cfg.num_slots - arrival_slot)
            dur_high = min(max_dur, max_feasible_dur)
            dur_low = min(min_dur, dur_high)
            duration_slots = int(rng.integers(dur_low, dur_high + 1))

            if is_urgent_sample:
                slack_slots = 0
            else:
                available_room = max(0, sim_cfg.num_slots - (arrival_slot + duration_slots))
                if available_room == 0:
                    slack_slots = 0
                else:
                    s_low = min(min_slack, available_room)
                    s_high = min(max_slack, available_room)
                    slack_slots = int(rng.integers(s_low, s_high + 1))

            deadline_slot = arrival_slot + duration_slots + slack_slots

            if effective_max_gpu > 0:
                gpu_count = int(rng.integers(effective_min_gpu, effective_max_gpu + 1))
            else:
                gpu_count = 0

            cpu_cores = max(2, gpu_count * cfg.cpu_cores_per_gpu) if gpu_count > 0 else 4
            memory_gb = max(8.0, gpu_count * cfg.memory_gb_per_gpu) if gpu_count > 0 else 16.0

            base_power = max(0.5, gpu_count * cfg.power_kw_per_gpu)
            power_jitter = float(rng.uniform(0.9, 1.1))
            power_kw = round(base_power * power_jitter, 3)
            estimated_energy_kwh = round(
                power_kw * duration_slots * sim_cfg.slot_duration_hours, 3
            )

            w_class: WorkloadClass = classify_workload(
                priority=priority,
                arrival_slot=arrival_slot,
                duration_slots=duration_slots,
                deadline_slot=deadline_slot,
            )

            jobs.append(
                WorkloadJob(
                    job_id=f"JOB-{idx:04d}",
                    workload_type=w_type,
                    priority=priority,
                    workload_class=w_class,
                    arrival_slot=arrival_slot,
                    duration_slots=duration_slots,
                    power_kw=power_kw,
                    estimated_energy_kwh=estimated_energy_kwh,
                    compute=ComputeRequirement(
                        gpu_count=gpu_count,
                        cpu_cores=cpu_cores,
                        memory_gb=memory_gb,
                    ),
                    deadline_slot=deadline_slot,
                    status=WorkloadStatus.PENDING,
                    is_synthetic=True,
                )
            )

        return jobs
