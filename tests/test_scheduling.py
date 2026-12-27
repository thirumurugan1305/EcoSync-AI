"""Comprehensive unit and integration tests for M2 schedulers and fair comparison."""

from datetime import datetime, timedelta
from typing import List

import pytest
from pydantic import ValidationError

from ecosync.config.settings import SchedulerConfig, SimulationConfig
from ecosync.environment import (
    EnvironmentSeries,
    SyntheticEnvironmentGenerator,
    TimeSlotEnvironment,
)
from ecosync.scheduling import EcoSyncScheduler, FCFSScheduler
from ecosync.simulation import SimulationEngine, compare_schedulers
from ecosync.workloads import (
    ComputeRequirement,
    WorkloadGenerator,
    WorkloadJob,
    WorkloadPriority,
    WorkloadStatus,
    WorkloadType,
)


def _make_custom_env(
    carbon_values: List[float],
    price_values: List[float],
    water_values: List[float],
) -> EnvironmentSeries:
    start = datetime(2027, 4, 1, 0, 0, 0)
    slots = [
        TimeSlotEnvironment(
            slot_index=i,
            timestamp=start + timedelta(hours=i),
            electricity_price_per_kwh=price_values[i],
            grid_carbon_intensity_gco2_per_kwh=carbon_values[i],
            outside_temp_c=26.0,
            relative_humidity_pct=55.0,
            cooling_water_factor_l_per_kwh=water_values[i],
            renewable_availability_pct=30.0,
        )
        for i in range(len(carbon_values))
    ]
    return EnvironmentSeries(slots=slots, slot_duration_minutes=60)


def _job(
    job_id: str,
    arrival: int,
    duration: int,
    deadline: int,
    priority: WorkloadPriority = WorkloadPriority.MEDIUM,
    power_kw: float = 10.0,
    gpus: int = 2,
    cpus: int = 8,
    mem: float = 32.0,
) -> WorkloadJob:
    return WorkloadJob(
        job_id=job_id,
        workload_type=WorkloadType.TRAINING,
        priority=priority,
        arrival_slot=arrival,
        duration_slots=duration,
        power_kw=power_kw,
        estimated_energy_kwh=power_kw * duration,
        compute=ComputeRequirement(gpu_count=gpus, cpu_cores=cpus, memory_gb=mem),
        deadline_slot=deadline,
    )


def test_fcfs_arrival_order_and_capacity_enforcement() -> None:
    """FCFS schedules jobs in arrival order and respects GPU/power limits."""
    sim_cfg = SimulationConfig(
        num_slots=6,
        max_power_kw=25.0,
        total_gpus=4,
        total_cpu_cores=32,
        total_memory_gb=128.0,
    )
    env = _make_custom_env([500.0] * 6, [6.0] * 6, [1.4] * 6)
    j1 = _job("J1", arrival=0, duration=2, deadline=4, gpus=4, power_kw=20.0)
    j2 = _job("J2", arrival=0, duration=2, deadline=5, gpus=2, power_kw=10.0)

    res = SimulationEngine(sim_cfg).run(
        jobs=[j2, j1], environment=env, scheduler=FCFSScheduler()
    )
    by_id = {j.job_id: j for j in res.jobs}

    # J1 sorts before J2 on tie-break, takes slots [0, 2); J2 waits until slot 2
    assert by_id["J1"].assigned_start_slot == 0
    assert by_id["J2"].assigned_start_slot == 2
    assert res.peak_power_kw <= 25.0


def test_ecosync_shifts_flexible_to_greener_cheaper_slot_and_runs_urgent_immediately() -> None:
    """Urgent job runs at arrival even in dirty slot; flexible job shifts to clean slot."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=100.0,
        total_gpus=16,
        total_cpu_cores=64,
        total_memory_gb=256.0,
    )
    # Slot 0 & 1: dirty & expensive; Slot 2 & 3: clean & cheap
    env = _make_custom_env(
        carbon_values=[800.0, 750.0, 200.0, 220.0],
        price_values=[10.0, 9.5, 4.0, 4.2],
        water_values=[2.0, 1.9, 1.0, 1.1],
    )
    urgent = _job(
        "J-URGENT",
        arrival=0,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.CRITICAL,
        gpus=2,
    )
    flexible = _job(
        "J-FLEX",
        arrival=0,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.LOW,
        gpus=2,
    )

    scheduler = EcoSyncScheduler(
        SchedulerConfig(
            carbon_weight=0.4,
            water_weight=0.2,
            cost_weight=0.3,
            power_weight=0.05,
            efficiency_weight=0.05,
            starvation_aging_weight=0.0,
        )
    )
    res = SimulationEngine(sim_cfg).run(
        jobs=[flexible, urgent], environment=env, scheduler=scheduler
    )
    by_id = {j.job_id: j for j in res.jobs}

    assert by_id["J-URGENT"].assigned_start_slot == 0
    assert by_id["J-FLEX"].assigned_start_slot == 2


def test_deadline_enforcement_and_unschedulable_jobs() -> None:
    """Jobs that cannot fit before their deadline or exceed cluster limits are rejected."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=20.0,
        total_gpus=2,
        total_cpu_cores=16,
        total_memory_gb=64.0,
    )
    env = _make_custom_env([400.0] * 4, [5.0] * 4, [1.3] * 4)

    j_fill = _job("J-FILL", arrival=0, duration=2, deadline=2, gpus=2, power_kw=15.0)
    j_miss = _job("J-MISS", arrival=0, duration=1, deadline=2, gpus=2, power_kw=10.0)
    j_huge = _job("J-HUGE", arrival=0, duration=1, deadline=4, gpus=8, power_kw=10.0)

    for sched in (FCFSScheduler(), EcoSyncScheduler()):
        res = SimulationEngine(sim_cfg).run(
            jobs=[j_fill, j_miss, j_huge], environment=env, scheduler=sched
        )
        by_id = {j.job_id: j for j in res.jobs}
        assert by_id["J-FILL"].status == WorkloadStatus.COMPLETED
        assert by_id["J-MISS"].status == WorkloadStatus.REJECTED
        assert by_id["J-HUGE"].status == WorkloadStatus.REJECTED


def test_flexible_workload_starvation_prevention() -> None:
    """Tight-deadline flexible job is prioritized so it is not starved by loose-slack jobs."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=50.0,
        total_gpus=2,
        total_cpu_cores=16,
        total_memory_gb=64.0,
    )
    # Slot 0 is clean, Slot 1 is dirty
    env = _make_custom_env(
        carbon_values=[200.0, 600.0, 200.0, 200.0],
        price_values=[4.0, 8.0, 4.0, 4.0],
        water_values=[1.0, 1.8, 1.0, 1.0],
    )
    loose_flex = _job(
        "J-LOOSE", arrival=0, duration=1, deadline=4, priority=WorkloadPriority.LOW, gpus=2
    )
    tight_flex = _job(
        "J-TIGHT", arrival=0, duration=1, deadline=1, priority=WorkloadPriority.MEDIUM, gpus=2
    )

    res = SimulationEngine(sim_cfg).run(
        jobs=[loose_flex, tight_flex], environment=env, scheduler=EcoSyncScheduler()
    )
    by_id = {j.job_id: j for j in res.jobs}

    # J-TIGHT must get slot 0 so neither job misses its deadline
    assert by_id["J-TIGHT"].status == WorkloadStatus.COMPLETED
    assert by_id["J-TIGHT"].assigned_start_slot == 0
    assert by_id["J-LOOSE"].status == WorkloadStatus.COMPLETED


def test_score_normalization_constant_environment_and_invalid_weights() -> None:
    """Constant environmental metrics normalize to 0 without NaN; invalid weights fail."""
    with pytest.raises(ValidationError):
        SchedulerConfig(
            carbon_weight=0.0,
            water_weight=0.0,
            power_weight=0.0,
            cost_weight=0.0,
            efficiency_weight=0.0,
        )
    with pytest.raises(ValidationError):
        SchedulerConfig(carbon_weight=-0.5)

    sim_cfg = SimulationConfig(num_slots=4, max_power_kw=100.0, total_gpus=8)
    env = _make_custom_env([500.0] * 4, [6.0] * 4, [1.5] * 4)
    job = _job("J-CONST", arrival=0, duration=1, deadline=4, priority=WorkloadPriority.LOW)

    res = SimulationEngine(sim_cfg).run(
        jobs=[job], environment=env, scheduler=EcoSyncScheduler()
    )
    assert res.jobs[0].status == WorkloadStatus.COMPLETED


def test_invalid_short_environment_raises_error_for_both_schedulers() -> None:
    """Schedulers reject an EnvironmentSeries shorter than sim_config.num_slots."""
    sim_cfg = SimulationConfig(num_slots=10)
    short_env = _make_custom_env([400.0] * 3, [5.0] * 3, [1.2] * 3)

    with pytest.raises(ValueError, match="slots"):
        FCFSScheduler().schedule([], short_env, SimulationEngine(sim_cfg).capacity, sim_cfg)
    with pytest.raises(ValueError, match="slots"):
        EcoSyncScheduler().schedule([], short_env, SimulationEngine(sim_cfg).capacity, sim_cfg)


def test_fair_comparison_reproducibility_and_identical_inputs() -> None:
    """compare_schedulers runs both algorithms fairly and reproducibly on identical inputs."""
    sim_cfg = SimulationConfig(num_slots=24, seed=42, max_power_kw=250.0, total_gpus=32)
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = WorkloadGenerator(simulation_config=sim_cfg).generate(num_jobs=25)

    schedulers = [FCFSScheduler(), EcoSyncScheduler()]
    report_1 = compare_schedulers(
        jobs=jobs, environment=env, sim_config=sim_cfg, schedulers=schedulers
    )
    report_2 = compare_schedulers(
        jobs=jobs, environment=env, sim_config=sim_cfg, schedulers=schedulers
    )

    assert report_1.metrics["FCFS_Baseline"] == report_2.metrics["FCFS_Baseline"]
    assert (
        report_1.metrics["EcoSync_MultiObjective"]
        == report_2.metrics["EcoSync_MultiObjective"]
    )

    df = report_1.to_dataframe()
    assert set(df["scheduler_name"]) == {"FCFS_Baseline", "EcoSync_MultiObjective"}
    assert (df["is_synthetic"] == True).all()  # noqa: E712
    assert (df["peak_power_kw"] <= sim_cfg.max_power_kw).all()


def test_ecosync_zero_gpu_cluster_and_aging_tiebreaker() -> None:
    """EcoSync handles 0-GPU CPU-only clusters and prefers earlier slot on constant env."""
    sim_cfg = SimulationConfig(
        num_slots=4, max_power_kw=100.0, total_gpus=0, total_cpu_cores=32, total_memory_gb=128.0
    )
    env = _make_custom_env([500.0] * 4, [6.0] * 4, [1.5] * 4)
    job = _job(
        "J-CPU-ONLY",
        arrival=0,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.LOW,
        gpus=0,
        cpus=4,
    )

    res = SimulationEngine(sim_cfg).run(
        jobs=[job],
        environment=env,
        scheduler=EcoSyncScheduler(SchedulerConfig(starvation_aging_weight=0.1)),
    )
    assert res.jobs[0].status == WorkloadStatus.COMPLETED
    assert res.jobs[0].assigned_start_slot == 0


def test_ecosync_weight_scaling_invariance() -> None:
    """Uniformly scaling all objective weights produces identical scheduling decisions."""
    sim_cfg = SimulationConfig(num_slots=24, seed=42, max_power_kw=250.0, total_gpus=32)
    env = SyntheticEnvironmentGenerator(simulation_config=sim_cfg).generate()
    jobs = WorkloadGenerator(simulation_config=sim_cfg).generate(num_jobs=15)

    cfg_1x = SchedulerConfig(
        carbon_weight=0.3,
        water_weight=0.2,
        power_weight=0.2,
        cost_weight=0.2,
        efficiency_weight=0.1,
        starvation_aging_weight=0.05,
    )
    cfg_5x = SchedulerConfig(
        carbon_weight=1.5,
        water_weight=1.0,
        power_weight=1.0,
        cost_weight=1.0,
        efficiency_weight=0.5,
        starvation_aging_weight=0.05,
    )

    plan_1x = EcoSyncScheduler(cfg_1x).schedule(
        jobs, env, SimulationEngine(sim_cfg).capacity, sim_cfg
    )
    plan_5x = EcoSyncScheduler(cfg_5x).schedule(
        jobs, env, SimulationEngine(sim_cfg).capacity, sim_cfg
    )
    assert plan_1x == plan_5x


def test_starvation_aging_disabled_vs_enabled_and_wait_duration_monotonicity() -> None:
    """Verify wait_ratio increases score monotonically and aging limits unnecessary deferral."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=100.0,
        total_gpus=4,
        total_cpu_cores=32,
        total_memory_gb=128.0,
    )
    # Slot 0: 520 gCO2, Slot 3: 500 gCO2 (only slightly cleaner, 3 slots later)
    env = _make_custom_env(
        carbon_values=[520.0, 600.0, 600.0, 500.0],
        price_values=[6.0, 6.0, 6.0, 6.0],
        water_values=[1.4, 1.4, 1.4, 1.4],
    )
    job = _job(
        "J-AGING",
        arrival=0,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.LOW,
        gpus=2,
    )

    # Aging disabled: shifts all the way to slot 3 for the small carbon improvement
    res_no_aging = SimulationEngine(sim_cfg).run(
        jobs=[job],
        environment=env,
        scheduler=EcoSyncScheduler(
            SchedulerConfig(
                carbon_weight=1.0,
                water_weight=0.0,
                power_weight=0.0,
                cost_weight=0.0,
                efficiency_weight=0.0,
                starvation_aging_weight=0.0,
            )
        ),
    )
    assert res_no_aging.jobs[0].assigned_start_slot == 3

    # Aging enabled: penalty for waiting 3 slots outweighs small carbon gain -> stays at slot 0
    sched_aging = EcoSyncScheduler(
        SchedulerConfig(
            carbon_weight=1.0,
            water_weight=0.0,
            power_weight=0.0,
            cost_weight=0.0,
            efficiency_weight=0.0,
            starvation_aging_weight=0.5,
        )
    )
    res_with_aging = SimulationEngine(sim_cfg).run(
        jobs=[job], environment=env, scheduler=sched_aging
    )
    assert res_with_aging.jobs[0].assigned_start_slot == 0

    # Verify score_candidate_slot increases strictly with waiting duration on equal env
    const_env = _make_custom_env([500.0] * 4, [6.0] * 4, [1.4] * 4)
    norm = sched_aging._compute_normalized_series(const_env, 4)
    from ecosync.scheduling.utils import init_slot_states

    slots = init_slot_states(const_env, sim_cfg)
    cap = SimulationEngine(sim_cfg).capacity
    s0 = sched_aging.score_candidate_slot(job, 0, slots, cap, norm)
    s1 = sched_aging.score_candidate_slot(job, 1, slots, cap, norm)
    s2 = sched_aging.score_candidate_slot(job, 2, slots, cap, norm)
    assert s0 < s1 < s2


def test_comparable_flexible_jobs_equal_deadlines_and_capacity_protection() -> None:
    """Two comparable flexible jobs with equal deadlines both meet deadlines within capacity."""
    sim_cfg = SimulationConfig(
        num_slots=4,
        max_power_kw=30.0,
        total_gpus=2,
        total_cpu_cores=16,
        total_memory_gb=64.0,
    )
    env = _make_custom_env(
        carbon_values=[500.0, 480.0, 460.0, 440.0],
        price_values=[6.0, 6.0, 6.0, 6.0],
        water_values=[1.4, 1.4, 1.4, 1.4],
    )
    # Equal deadlines (slot 4) and identical resource requirements (all 2 GPUs)
    j_waited_longer = _job(
        "J-EARLY",
        arrival=0,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.MEDIUM,
        power_kw=20.0,
        gpus=2,
    )
    j_arrived_later = _job(
        "J-LATE",
        arrival=2,
        duration=1,
        deadline=4,
        priority=WorkloadPriority.MEDIUM,
        power_kw=20.0,
        gpus=2,
    )

    for aging_w in (0.0, 0.2):
        res = SimulationEngine(sim_cfg).run(
            jobs=[j_waited_longer, j_arrived_later],
            environment=env,
            scheduler=EcoSyncScheduler(SchedulerConfig(starvation_aging_weight=aging_w)),
        )
        by_id = {j.job_id: j for j in res.jobs}
        assert by_id["J-EARLY"].status == WorkloadStatus.COMPLETED
        assert by_id["J-LATE"].status == WorkloadStatus.COMPLETED
        assert by_id["J-EARLY"].assigned_start_slot != by_id["J-LATE"].assigned_start_slot
        assert res.missed_deadline_jobs == []
        assert res.peak_power_kw <= sim_cfg.max_power_kw
