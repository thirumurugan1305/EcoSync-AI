"""Main Streamlit application entry point for EcoSync AI (M3)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import streamlit as st

from ecosync.config import EcoSyncConfig, load_config
from ecosync.dashboard.components import (
    load_dashboard_css,
    render_empty_state,
    render_header,
    render_sidebar,
)
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.layout import get_dashboard_blueprint
from ecosync.dashboard.pages.about_methodology import render_about_methodology_page
from ecosync.dashboard.pages.overview import render_overview_page
from ecosync.dashboard.pages.reports_history import render_reports_history_page
from ecosync.dashboard.pages.scheduler_comparison import (
    render_scheduler_comparison_page,
)
from ecosync.dashboard.pages.scheduling_insights import render_scheduling_insights_page
from ecosync.dashboard.pages.simulation_lab import render_simulation_lab_page
from ecosync.dashboard.pages.sustainability_analytics import (
    render_sustainability_analytics_page,
)
from ecosync.dashboard.pages.workload_mgmt import render_workload_mgmt_page
from ecosync.dashboard.services import (
    DashboardSessionData,
    execute_dashboard_simulation,
)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "default_config.yaml"
_HISTORY_PATH = Path(__file__).resolve().parents[2] / "data" / "simulation_history.json"


def _get_default_config() -> EcoSyncConfig:
    if "lab_config" not in st.session_state:
        st.session_state["lab_config"] = load_config(_DEFAULT_CONFIG_PATH)
    return st.session_state["lab_config"]


def run_app() -> None:
    """Configure and render the eight-page EcoSync AI Streamlit dashboard."""
    st.set_page_config(
        page_title="EcoSync AI — Simulation Suite",
        page_icon="🌿",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_dashboard_css()

    history_store = SimulationHistoryStore(_HISTORY_PATH)
    default_cfg = _get_default_config()

    if "active_page" not in st.session_state:
        st.session_state["active_page"] = "overview"

    session: Optional[DashboardSessionData] = st.session_state.get("sim_session")
    selected_page = render_sidebar(
        active_section_id=st.session_state["active_page"],
        has_active_sim=session is not None,
    )
    if selected_page != st.session_state["active_page"]:
        st.session_state["active_page"] = selected_page
        st.rerun()

    blueprint = {s.section_id: s for s in get_dashboard_blueprint()}
    current_section = blueprint[st.session_state["active_page"]]

    render_header(
        title=current_section.title,
        timestamp_utc=session.timestamp_utc if session else None,
        seed=session.config.simulation.seed if session else None,
    )

    page_id = current_section.section_id
    if page_id == "simulation_lab":
        render_simulation_lab_page(session, history_store, default_cfg)
        return
    if page_id == "reports_history":
        render_reports_history_page(history_store)
        return
    if page_id == "about_methodology":
        render_about_methodology_page()
        return

    # Pages 1-5 require an executed simulation; show honest empty state otherwise
    if session is None:
        if render_empty_state():
            with st.spinner("Running default synthetic simulation (FCFS vs EcoSync)..."):
                st.session_state["sim_session"] = execute_dashboard_simulation(
                    config=default_cfg,
                    scheduler_mode="comparison",
                    history_store=history_store,
                )
            st.rerun()
        return

    if page_id == "overview":
        render_overview_page(session)
    elif page_id == "workload_mgmt":
        render_workload_mgmt_page(session)
    elif page_id == "scheduler_comparison":
        render_scheduler_comparison_page(session)
    elif page_id == "scheduling_insights":
        render_scheduling_insights_page(session)
    elif page_id == "sustainability_analytics":
        render_sustainability_analytics_page(session)
