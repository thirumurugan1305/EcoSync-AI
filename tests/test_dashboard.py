"""Comprehensive unit and integration tests for M3 dashboard services & UI."""

from pathlib import Path

import pytest

from ecosync.config import EcoSyncConfig, load_config
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.layout import get_dashboard_blueprint
from ecosync.dashboard.services import (
    build_comparison_table,
    build_slot_sustainability_series,
    build_timeline_records,
    build_workload_dataframe,
    execute_dashboard_simulation,
    export_history_csv,
    export_run_report_csv,
)
from ecosync.dashboard.theme import COLOR_PALETTE


def test_eight_page_blueprint_and_design_tokens() -> None:
    """Verify 8-page navigation blueprint and authoritative light-mode palette."""
    sections = get_dashboard_blueprint()
    assert len(sections) == 8
    assert [s.section_id for s in sections] == [
        "overview",
        "workload_mgmt",
        "scheduler_comparison",
        "scheduling_insights",
        "sustainability_analytics",
        "simulation_lab",
        "reports_history",
        "about_methodology",
    ]
    assert COLOR_PALETTE.primary == "#004526"
    assert COLOR_PALETTE.sidebar == "#183D28"
    assert COLOR_PALETTE.accent == "#B8E635"
    assert COLOR_PALETTE.background == "#F8FAF4"


def test_empty_history_state(tmp_path: Path) -> None:
    """Empty history store returns an empty list without fabricating runs."""
    store = SimulationHistoryStore(tmp_path / "missing_history.json")
    assert store.list_entries() == []
    assert store.next_run_id() == "SIM-2026-001"
    assert export_history_csv(store.list_entries()) == ""


def test_dashboard_simulation_execution_persistence_and_exports(tmp_path: Path) -> None:
    """execute_dashboard_simulation runs real M1/M2 engine, persists, and exports CSV."""
    cfg = load_config("config/default_config.yaml")
    store = SimulationHistoryStore(tmp_path / "history.json")

    session = execute_dashboard_simulation(
        config=cfg,
        scheduler_mode="comparison",
        history_store=store,
    )
    assert session.run_id == "SIM-2026-001"
    assert session.comparison_report is not None
    assert len(session.primary_result.jobs) == cfg.workloads.num_jobs

    entries = store.list_entries()
    assert len(entries) == 1
    assert entries[0].status == "Completed"
    assert entries[0].is_synthetic is True

    history_csv = export_history_csv(entries)
    assert "SIM-2026-001" in history_csv
    run_csv = export_run_report_csv(entries[0])
    assert "FCFS_Baseline" in run_csv
    assert "EcoSync_MultiObjective" in run_csv


def test_dashboard_invalid_execution_logs_failed_run(tmp_path: Path) -> None:
    """Invalid scheduler_mode logs a Failed entry and raises ValueError."""
    cfg = EcoSyncConfig()
    store = SimulationHistoryStore(tmp_path / "history.json")

    with pytest.raises(ValueError, match="Unsupported scheduler_mode"):
        execute_dashboard_simulation(
            config=cfg,
            scheduler_mode="invalid_mode",
            history_store=store,
        )

    entries = store.list_entries()
    assert len(entries) == 1
    assert entries[0].status == "Failed"
    assert "Unsupported scheduler_mode" in (entries[0].error_message or "")


def test_workload_filtering_comparison_and_chart_data(tmp_path: Path) -> None:
    """Verify workload filters, comparison table, and slot chart data match simulation."""
    cfg = load_config("config/default_config.yaml")
    session = execute_dashboard_simulation(
        config=cfg,
        scheduler_mode="comparison",
        history_store=SimulationHistoryStore(tmp_path / "history.json"),
    )

    all_df = build_workload_dataframe(session.primary_result, session.environment)
    assert len(all_df) == len(session.primary_result.jobs)

    urgent_df = build_workload_dataframe(
        session.primary_result, session.environment, class_filter="Urgent"
    )
    assert (urgent_df["classification"] == "Urgent").all()

    search_df = build_workload_dataframe(
        session.primary_result, session.environment, search_query="JOB-0001"
    )
    assert len(search_df) == 1
    assert search_df.iloc[0]["job_id"] == "JOB-0001"

    assert session.comparison_report is not None
    comp_df = build_comparison_table(session.comparison_report)
    assert "Carbon Emissions" in comp_df["Metric"].tolist()
    assert "Average Waiting Time" in comp_df["Metric"].tolist()

    slot_df = build_slot_sustainability_series(session.primary_result)
    assert len(slot_df) == cfg.simulation.num_slots
    assert slot_df["energy_kwh"].sum() == pytest.approx(
        session.primary_sustainability.dimensions.electricity_kwh, rel=1e-3
    )

    timeline_df = build_timeline_records(session.primary_result)
    assert len(timeline_df) == len(session.primary_result.completed_jobs)


def test_simulation_lab_defaults_and_reset_state() -> None:
    """Verify Simulation Lab defaults and force=True reset restores all widget keys."""
    from ecosync.dashboard.pages.simulation_lab import (
        apply_lab_defaults,
        get_lab_default_values,
    )

    cfg = load_config("config/default_config.yaml")
    defaults = get_lab_default_values(cfg)
    assert defaults["lab_num_jobs"] == cfg.workloads.num_jobs
    assert defaults["lab_seed"] == cfg.simulation.seed

    state: dict = {}
    apply_lab_defaults(state, cfg, force=False)
    assert state["lab_num_jobs"] == cfg.workloads.num_jobs

    # Simulate user edits
    state["lab_num_jobs"] = 99
    state["lab_seed"] = 777
    state["lab_slot_mins"] = 15

    # Non-forced call preserves user edits
    apply_lab_defaults(state, cfg, force=False)
    assert state["lab_num_jobs"] == 99

    # Forced reset restores all defaults
    apply_lab_defaults(state, cfg, force=True)
    assert state["lab_num_jobs"] == cfg.workloads.num_jobs
    assert state["lab_seed"] == cfg.simulation.seed
    assert state["lab_slot_mins"] == cfg.simulation.slot_duration_minutes
