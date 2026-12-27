"""Page 3: Scheduler Comparison (reference: schedular_comparison.png)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ecosync.dashboard.components import apply_ecosync_plotly_theme
from ecosync.dashboard.services import DashboardSessionData, build_comparison_table
from ecosync.dashboard.theme import COLOR_PALETTE


def render_scheduler_comparison_page(session: DashboardSessionData) -> None:
    """Render Page 3: Fair FCFS Baseline vs EcoSync Multi-Objective comparison."""
    report = session.comparison_report
    if (
        report is None
        or "FCFS_Baseline" not in report.metrics
        or "EcoSync_MultiObjective" not in report.metrics
    ):
        st.warning(
            "Comparison data is unavailable because the last run executed a single scheduler. "
            "Select 'Comparison (FCFS vs EcoSync)' in Simulation Lab to compare both fairly."
        )
        return

    fcfs = report.metrics["FCFS_Baseline"]
    eco = report.metrics["EcoSync_MultiObjective"]
    sim_cfg = session.config.simulation

    st.info(
        f"**Fair Comparison Basis (Simulated Synthetic Data):** Both schedulers executed on "
        f"identical inputs — `{len(session.jobs)}` synthetic workloads, `{sim_cfg.num_slots}` slots "
        f"× `{sim_cfg.slot_duration_minutes}` min, `{sim_cfg.max_power_kw:.1f} kW` power cap, "
        f"`{sim_cfg.total_gpus}` GPUs, `{sim_cfg.total_cpu_cores}` CPU cores, "
        f"`{sim_cfg.total_memory_gb:.0f} GB` RAM, seed `{sim_cfg.seed}`."
    )

    # Row 1: Two Scheduler Summary Cards
    c_fcfs, c_eco = st.columns(2)
    with c_fcfs:
        fcfs_sla = (
            (fcfs.completed_jobs - fcfs.missed_deadlines) / fcfs.total_jobs * 100.0
            if fcfs.total_jobs > 0
            else 0.0
        )
        st.markdown(
            f"""
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <div class="eco-card-title">FCFS Baseline Scheduler</div>
                    <span class="eco-pill-timestamp">Baseline</span>
                </div>
                <div class="eco-card-subtitle">First-Come, First-Served arrival-order dispatching without carbon or tariff awareness.</div>
                <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;box-sizing:border-box;">
                    <div style="background:#F2F4EF;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#404942;">Completed</div>
                        <div class="eco-mono" style="font-size:14px;font-weight:700;">{fcfs.completed_jobs} / {fcfs.total_jobs}</div>
                    </div>
                    <div style="background:#F2F4EF;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#404942;">Avg Wait</div>
                        <div class="eco-mono" style="font-size:14px;font-weight:700;">{fcfs.average_waiting_slots:.2f} slots</div>
                    </div>
                    <div style="background:#F2F4EF;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#404942;">SLA Compliance</div>
                        <div class="eco-mono" style="font-size:14px;font-weight:700;">{max(0.0, fcfs_sla):.1f}%</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c_eco:
        eco_sla = (
            (eco.completed_jobs - eco.missed_deadlines) / eco.total_jobs * 100.0
            if eco.total_jobs > 0
            else 0.0
        )
        st.markdown(
            f"""
            <div class="eco-card-featured">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <div class="eco-card-title" style="color:#FFFFFF;">EcoSync Multi-Objective Scheduler</div>
                    <span class="eco-badge eco-badge-lime">Multi-Objective</span>
                </div>
                <div style="font-size:12px;color:#D1E7D8;margin-bottom:12px;">
                    Immediate urgent dispatch with flexible-job shifting across carbon, water, power, cost, and compute efficiency.
                </div>
                <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;box-sizing:border-box;">
                    <div style="background:#14472B;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#C8DED0;">Completed</div>
                        <div class="eco-mono" style="font-size:15px;font-weight:700;color:#FFFFFF;">{eco.completed_jobs} / {eco.total_jobs}</div>
                    </div>
                    <div style="background:#14472B;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#C8DED0;">Avg Wait</div>
                        <div class="eco-mono" style="font-size:15px;font-weight:700;color:#FFFFFF;">{eco.average_waiting_slots:.2f} slots</div>
                    </div>
                    <div style="background:#14472B;border-radius:10px;padding:10px;min-width:0;">
                        <div style="font-size:11px;color:#C8DED0;">SLA Compliance</div>
                        <div class="eco-mono" style="font-size:15px;font-weight:700;color:#B8E635;">{max(0.0, eco_sla):.1f}%</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Row 2: Multi-Metric Comparison Chart + Turnaround & Utilisation Delta
    col_bar, col_delta = st.columns([7, 5])
    with col_bar:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Multi-Metric Comparison</div>
                <div class="eco-card-subtitle">Actual simulated totals (Carbon, Energy, Water, Cost)</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        categories = ["Energy (kWh)", "Carbon (kg CO₂e)", "Water (L)", "Cost"]
        fcfs_vals = [
            fcfs.total_energy_kwh,
            fcfs.total_carbon_kg,
            fcfs.total_cooling_water_liters,
            fcfs.total_electricity_cost,
        ]
        eco_vals = [
            eco.total_energy_kwh,
            eco.total_carbon_kg,
            eco.total_cooling_water_liters,
            eco.total_electricity_cost,
        ]
        fig = go.Figure(
            data=[
                go.Bar(
                    name="FCFS Baseline",
                    x=categories,
                    y=fcfs_vals,
                    marker_color=COLOR_PALETTE.chart_slate,
                ),
                go.Bar(
                    name="EcoSync AI",
                    x=categories,
                    y=eco_vals,
                    marker_color=COLOR_PALETTE.chart_forest,
                ),
            ]
        )
        fig.update_layout(barmode="group", yaxis_title="Simulated Value")
        apply_ecosync_plotly_theme(fig, height=280)
        st.plotly_chart(fig, use_container_width=True)

    with col_delta:
        st.markdown(
            f"""
            <div class="eco-card">
                <div class="eco-card-title">Turnaround & Utilisation Trade-offs</div>
                <div class="eco-card-subtitle">Actual operational shifts between FCFS and EcoSync</div>
                <div style="background:#F2F4EF;border-radius:10px;padding:12px;margin-bottom:10px;display:flex;justify-content:space-between;">
                    <span>Avg Waiting Time</span>
                    <span class="eco-mono">{fcfs.average_waiting_slots:.2f} → <strong>{eco.average_waiting_slots:.2f} slots</strong></span>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:12px;margin-bottom:10px;display:flex;justify-content:space-between;">
                    <span>Avg Completion Slot</span>
                    <span class="eco-mono">{fcfs.average_completion_slot:.2f} → <strong>{eco.average_completion_slot:.2f}</strong></span>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:12px;margin-bottom:10px;display:flex;justify-content:space-between;">
                    <span>GPU Utilisation</span>
                    <span class="eco-mono">{fcfs.avg_gpu_utilization_pct:.2f}% → <strong>{eco.avg_gpu_utilization_pct:.2f}%</strong></span>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:12px;display:flex;justify-content:space-between;">
                    <span>Peak Power Demand</span>
                    <span class="eco-mono">{fcfs.peak_power_kw:.2f} → <strong>{eco.peak_power_kw:.2f} kW</strong></span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Row 3: Full Comparison Results Table
    st.markdown(
        """
        <div class="eco-card">
            <div class="eco-card-title">Comparison Results Table (Simulated Synthetic Data)</div>
            <div class="eco-card-subtitle">All 13 operational and sustainability metrics computed with identical formulas</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    comp_df = build_comparison_table(report)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)
