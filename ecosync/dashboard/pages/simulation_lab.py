"""Page 6: Simulation Lab (reference: simulation_lab.png)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, MutableMapping, Optional

import plotly.graph_objects as go
import streamlit as st
from pydantic import ValidationError

from ecosync.config import EcoSyncConfig, load_config
from ecosync.dashboard.components import apply_ecosync_plotly_theme, render_kpi_card
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.services import (
    DashboardSessionData,
    build_slot_sustainability_series,
    execute_dashboard_simulation,
)
from ecosync.dashboard.theme import COLOR_PALETTE

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "default_config.yaml"

SCHEDULER_OPTIONS = [
    "Comparison (FCFS vs EcoSync)",
    "EcoSync AI",
    "FCFS Baseline",
]


def get_lab_default_values(cfg: EcoSyncConfig) -> Dict[str, Any]:
    """Return canonical default widget values derived from an EcoSyncConfig."""
    slot_mins = (
        cfg.simulation.slot_duration_minutes
        if cfg.simulation.slot_duration_minutes in [15, 30, 60]
        else 60
    )
    return {
        "lab_num_jobs": int(cfg.workloads.num_jobs),
        "lab_num_slots": int(cfg.simulation.num_slots),
        "lab_slot_mins": int(slot_mins),
        "lab_urgent_pct": int(round(cfg.workloads.urgent_ratio * 100)),
        "lab_seed": int(cfg.simulation.seed),
        "lab_total_gpus": int(cfg.simulation.total_gpus),
        "lab_total_cpu_cores": int(cfg.simulation.total_cpu_cores),
        "lab_total_memory_gb": float(cfg.simulation.total_memory_gb),
        "lab_max_power_kw": float(cfg.simulation.max_power_kw),
        "lab_base_price": float(cfg.environment.base_electricity_price),
        "lab_base_carbon": float(cfg.environment.base_carbon_intensity),
        "lab_base_temp": float(cfg.environment.base_temperature_c),
        "lab_base_wue": float(cfg.environment.base_cooling_water_l_per_kwh),
        "lab_scheduler_choice": SCHEDULER_OPTIONS[0],
        "lab_w_carbon": float(cfg.scheduler.carbon_weight),
        "lab_w_water": float(cfg.scheduler.water_weight),
        "lab_w_power": float(cfg.scheduler.power_weight),
        "lab_w_cost": float(cfg.scheduler.cost_weight),
        "lab_w_eff": float(cfg.scheduler.efficiency_weight),
    }


def apply_lab_defaults(
    state: MutableMapping[str, Any],
    cfg: EcoSyncConfig,
    force: bool = False,
) -> None:
    """Populate Simulation Lab widget keys in session state (only missing unless force=True)."""
    defaults = get_lab_default_values(cfg)
    for key, val in defaults.items():
        if force or key not in state:
            state[key] = val


def render_simulation_lab_page(
    session: Optional[DashboardSessionData],
    history_store: SimulationHistoryStore,
    default_config: EcoSyncConfig,
) -> Optional[DashboardSessionData]:
    """Render Page 6: Interactive Simulation Lab executing the real M1/M2 engine."""
    if st.session_state.pop("lab_pending_reset", False):
        fresh_cfg = load_config(_DEFAULT_CONFIG_PATH)
        st.session_state["lab_config"] = fresh_cfg
        apply_lab_defaults(st.session_state, fresh_cfg, force=True)
    else:
        apply_lab_defaults(st.session_state, default_config, force=False)

    updated_session = session
    col_cfg, col_out = st.columns([6, 6])

    with col_cfg:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Synthetic Simulation Configuration</div>
                <div class="eco-card-subtitle">All workloads and grid conditions are synthetically generated locally.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("simulation_lab_form"):
            r1a, r1b = st.columns(2)
            with r1a:
                num_jobs = st.number_input(
                    "Workload Count",
                    min_value=1,
                    max_value=500,
                    step=1,
                    key="lab_num_jobs",
                )
            with r1b:
                num_slots = st.number_input(
                    "Simulation Slots",
                    min_value=4,
                    max_value=168,
                    step=1,
                    key="lab_num_slots",
                )

            r2a, r2b = st.columns(2)
            with r2a:
                slot_mins = st.selectbox(
                    "Slot Interval (min)",
                    options=[15, 30, 60],
                    key="lab_slot_mins",
                )
            with r2b:
                urgent_pct = st.number_input(
                    "Urgent Workloads (%)",
                    min_value=0,
                    max_value=100,
                    step=5,
                    key="lab_urgent_pct",
                )

            seed = st.number_input(
                "Random Seed",
                min_value=0,
                max_value=999999,
                step=1,
                key="lab_seed",
            )

            st.markdown("**Resource Capacity Settings (Synthetic Cluster)**")
            h1, h2 = st.columns(2)
            with h1:
                total_gpus = st.number_input(
                    "GPUs",
                    min_value=0,
                    max_value=1024,
                    step=4,
                    key="lab_total_gpus",
                )
                total_memory_gb = st.number_input(
                    "Memory (GB)",
                    min_value=16.0,
                    max_value=65536.0,
                    step=128.0,
                    key="lab_total_memory_gb",
                )
            with h2:
                total_cpu_cores = st.number_input(
                    "CPU Cores",
                    min_value=4,
                    max_value=8192,
                    step=16,
                    key="lab_total_cpu_cores",
                )
                max_power_kw = st.number_input(
                    "Max Power Cap (kW)",
                    min_value=10.0,
                    max_value=50000.0,
                    step=25.0,
                    key="lab_max_power_kw",
                )

            st.markdown("**Synthetic Environmental Parameters**")
            e1, e2 = st.columns(2)
            with e1:
                base_price = st.number_input(
                    "Base Electricity Price",
                    min_value=0.1,
                    max_value=100.0,
                    step=0.5,
                    key="lab_base_price",
                )
                base_temp = st.number_input(
                    "Base Temperature (°C)",
                    min_value=-20.0,
                    max_value=55.0,
                    step=1.0,
                    key="lab_base_temp",
                )
            with e2:
                base_carbon = st.number_input(
                    "Base Carbon (gCO₂/kWh)",
                    min_value=10.0,
                    max_value=1500.0,
                    step=20.0,
                    key="lab_base_carbon",
                )
                base_wue = st.number_input(
                    "Base WUE (L/kWh)",
                    min_value=0.1,
                    max_value=10.0,
                    step=0.1,
                    key="lab_base_wue",
                )

            scheduler_choice = st.radio(
                "Scheduler Selection",
                options=SCHEDULER_OPTIONS,
                horizontal=True,
                key="lab_scheduler_choice",
            )

            with st.expander("EcoSync Multi-Objective Weights", expanded=False):
                w1, w2 = st.columns(2)
                with w1:
                    w_carbon = st.number_input(
                        "Carbon Weight",
                        min_value=0.0,
                        max_value=10.0,
                        step=0.05,
                        key="lab_w_carbon",
                    )
                    w_cost = st.number_input(
                        "Cost Weight",
                        min_value=0.0,
                        max_value=10.0,
                        step=0.05,
                        key="lab_w_cost",
                    )
                    w_power = st.number_input(
                        "Power Weight",
                        min_value=0.0,
                        max_value=10.0,
                        step=0.05,
                        key="lab_w_power",
                    )
                with w2:
                    w_water = st.number_input(
                        "Water Weight",
                        min_value=0.0,
                        max_value=10.0,
                        step=0.05,
                        key="lab_w_water",
                    )
                    w_eff = st.number_input(
                        "Efficiency Weight",
                        min_value=0.0,
                        max_value=10.0,
                        step=0.05,
                        key="lab_w_eff",
                    )

            btn_run, btn_reset = st.columns([2, 1])
            with btn_run:
                run_clicked = st.form_submit_button(
                    "▶ Run Simulation", type="primary", use_container_width=True
                )
            with btn_reset:
                reset_clicked = st.form_submit_button(
                    "Reset", use_container_width=True
                )

        if reset_clicked:
            st.session_state["lab_pending_reset"] = True
            st.rerun()

        if run_clicked:
            mode_map = {
                "Comparison (FCFS vs EcoSync)": "comparison",
                "EcoSync AI": "ecosync",
                "FCFS Baseline": "fcfs",
            }
            try:
                cfg_dict = default_config.model_dump()
                cfg_dict["simulation"].update(
                    {
                        "seed": int(seed),
                        "num_slots": int(num_slots),
                        "slot_duration_minutes": int(slot_mins),
                        "max_power_kw": float(max_power_kw),
                        "total_gpus": int(total_gpus),
                        "total_cpu_cores": int(total_cpu_cores),
                        "total_memory_gb": float(total_memory_gb),
                    }
                )
                cfg_dict["workloads"].update(
                    {
                        "num_jobs": int(num_jobs),
                        "urgent_ratio": float(urgent_pct) / 100.0,
                    }
                )
                cfg_dict["environment"].update(
                    {
                        "base_electricity_price": float(base_price),
                        "base_carbon_intensity": float(base_carbon),
                        "base_temperature_c": float(base_temp),
                        "base_cooling_water_l_per_kwh": float(base_wue),
                    }
                )
                cfg_dict["scheduler"].update(
                    {
                        "carbon_weight": float(w_carbon),
                        "water_weight": float(w_water),
                        "power_weight": float(w_power),
                        "cost_weight": float(w_cost),
                        "efficiency_weight": float(w_eff),
                    }
                )
                validated_cfg = EcoSyncConfig.model_validate(cfg_dict)
                with st.spinner("Executing M1/M2 simulation engine..."):
                    updated_session = execute_dashboard_simulation(
                        config=validated_cfg,
                        scheduler_mode=mode_map[scheduler_choice],
                        history_store=history_store,
                    )
                st.session_state["sim_session"] = updated_session
                st.session_state["lab_config"] = validated_cfg
                st.success(
                    f"Run {updated_session.run_id} completed ({updated_session.primary_scheduler_name})."
                )
            except (ValidationError, ValueError) as exc:
                st.error(f"Invalid simulation configuration: {exc}")

    with col_out:
        if updated_session is None:
            st.markdown(
                """
                <div class="eco-empty-state">
                    <div class="eco-card-title">Ready to Simulate</div>
                    <div class="eco-card-subtitle">
                        Configure parameters on the left and click <strong>Run Simulation</strong> to execute the M1/M2 engine.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            return None

        res = updated_session.primary_result
        sust = updated_session.primary_sustainability
        st.markdown(
            f"""
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <strong>● Simulation Status: {updated_session.run_id}</strong>
                    <span class="eco-badge eco-badge-completed">Completed</span>
                </div>
                <div style="width:100%;height:8px;background:#DCE5DB;border-radius:9999px;overflow:hidden;margin-bottom:8px;">
                    <div style="width:100%;height:100%;background:#B8E635;"></div>
                </div>
                <div style="font-size:12px;color:#404942;">
                    Synthetic workload trace generated locally (seed {updated_session.config.simulation.seed}). No live data-centre hardware is connected.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        k1, k2, k3 = st.columns(3)
        with k1:
            render_kpi_card(
                "Completed Tasks",
                f"{len(res.completed_jobs)} / {len(res.jobs)}",
                subtitle=f"Rejected: {len(res.rejected_jobs)}",
            )
        with k2:
            render_kpi_card(
                "Simulated Energy",
                f"{sust.dimensions.electricity_kwh:.2f}",
                unit="kWh",
                subtitle=f"{updated_session.config.simulation.num_slots} slots",
            )
        with k3:
            render_kpi_card(
                "Simulated Carbon",
                f"{sust.dimensions.carbon_emissions_kg:.2f}",
                unit="kg",
                subtitle="Synthetic grid curve",
            )

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        slot_df = build_slot_sustainability_series(res)
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="eco-card-title">Simulation Output: Active Jobs vs Grid Carbon</div>
                        <div class="eco-card-subtitle">Actual slot-level execution against synthetic carbon intensity</div>
                    </div>
                    <span class="eco-pill-synthetic">Synthetic Output</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=slot_df["timestamp"],
                y=slot_df["active_jobs"],
                name="Active Jobs",
                marker_color=COLOR_PALETTE.chart_forest,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=slot_df["timestamp"],
                y=slot_df["grid_carbon_gco2_kwh"],
                name="Grid Carbon (gCO₂/kWh)",
                yaxis="y2",
                line={"color": COLOR_PALETTE.chart_lime, "width": 2.5},
            )
        )
        fig.update_layout(
            xaxis_title="Time Slot",
            yaxis_title="Active Jobs",
            yaxis2={"title": "gCO₂/kWh", "overlaying": "y", "side": "right"},
            legend={"orientation": "h", "y": 1.12},
        )
        apply_ecosync_plotly_theme(fig, height=300)
        st.plotly_chart(fig, use_container_width=True)

    return updated_session
