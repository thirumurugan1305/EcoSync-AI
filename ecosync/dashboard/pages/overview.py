"""Page 1: Overview Dashboard (reference: overview_dashboard.png)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ecosync.dashboard.components import (
    apply_ecosync_plotly_theme,
    render_kpi_card,
    render_progress_bar,
)
from ecosync.dashboard.services import (
    DashboardSessionData,
    build_slot_sustainability_series,
    explain_job_decision,
)
from ecosync.dashboard.theme import COLOR_PALETTE


def render_overview_page(session: DashboardSessionData) -> None:
    """Render Page 1: Overview Dashboard using actual simulation results."""
    res = session.primary_result
    sust = session.primary_sustainability
    total_jobs = len(res.jobs)
    completed_count = len(res.completed_jobs)
    comp_pct = (completed_count / total_jobs * 100.0) if total_jobs > 0 else 0.0

    # Row 1: 5 KPI Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            label="Total Workloads",
            value=f"{total_jobs:,}",
            subtitle=f"Synthetic batch · {res.simulation_config.num_slots} slots",
            icon="🗂️",
        )
    with c2:
        render_kpi_card(
            label="Completed Workloads",
            value=f"{completed_count:,}",
            subtitle=f"{comp_pct:.1f}% simulated completion",
            icon="✅",
        )
    with c3:
        render_kpi_card(
            label="Avg GPU Utilisation",
            value=f"{sust.avg_gpu_utilization_pct:.1f}",
            unit="%",
            subtitle=f"Peak power {sust.peak_power_kw:.1f} kW",
            icon="🖥️",
        )
    with c4:
        render_kpi_card(
            label="Total Energy",
            value=f"{sust.dimensions.electricity_kwh:.2f}",
            unit="kWh",
            subtitle=f"{session.primary_scheduler_name}",
            icon="⚡",
            featured=True,
        )
    with c5:
        render_kpi_card(
            label="Carbon Emissions",
            value=f"{sust.dimensions.carbon_emissions_kg:.2f}",
            unit="kg",
            subtitle="Synthetic grid intensity model",
            icon="CO₂",
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 2: Workload Execution Overview + Resource Utilisation
    slot_df = build_slot_sustainability_series(res)
    col_chart, col_res = st.columns([7, 5])

    with col_chart:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="eco-card-title">Workload Execution Overview</div>
                        <div class="eco-card-subtitle">Simulated concurrency per time slot (lime = lower grid carbon)</div>
                    </div>
                    <span class="eco-pill-timestamp">Synthetic Window</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        median_carbon = float(slot_df["grid_carbon_gco2_kwh"].median()) if not slot_df.empty else 0.0
        bar_colors = [
            COLOR_PALETTE.chart_lime if c <= median_carbon else COLOR_PALETTE.chart_forest
            for c in slot_df["grid_carbon_gco2_kwh"]
        ]
        fig = go.Figure(
            go.Bar(
                x=slot_df["timestamp"],
                y=slot_df["active_jobs"],
                marker_color=bar_colors,
                marker_line_width=0,
                hovertemplate="Slot %{x}<br>Active Jobs: %{y}<extra></extra>",
            )
        )
        fig.update_layout(
            xaxis_title="Time Slot",
            yaxis_title="Active Workloads",
            showlegend=False,
        )
        apply_ecosync_plotly_theme(fig, height=275)
        st.plotly_chart(fig, use_container_width=True)

    with col_res:
        peak_gpu = max((s.used_gpus for s in res.slot_states), default=0)
        peak_cpu = max((s.used_cpu_cores for s in res.slot_states), default=0)
        peak_mem = max((s.used_memory_gb for s in res.slot_states), default=0.0)
        cap = res.capacity
        avg_mem_pct = float(slot_df["mem_util_pct"].mean()) if not slot_df.empty else 0.0

        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Resource Utilisation</div>
                <div class="eco-card-subtitle">Simulated hardware pool capacity (mean load / peak allocated)</div>
            """,
            unsafe_allow_html=True,
        )
        render_progress_bar(
            label="GPU Node Pool",
            right_text=f"{sust.avg_gpu_utilization_pct:.1f}% Avg",
            pct=sust.avg_gpu_utilization_pct,
            subtext=f"Peak {peak_gpu} / {cap.total_gpus} simulated GPUs allocated",
            color=COLOR_PALETTE.chart_forest,
        )
        render_progress_bar(
            label="CPU Compute Cluster",
            right_text=f"{sust.avg_cpu_utilization_pct:.1f}% Avg",
            pct=sust.avg_cpu_utilization_pct,
            subtext=f"Peak {peak_cpu} / {cap.total_cpu_cores} simulated cores active",
            color=COLOR_PALETTE.chart_sage,
        )
        render_progress_bar(
            label="System Memory (RAM)",
            right_text=f"{avg_mem_pct:.1f}% Avg",
            pct=avg_mem_pct,
            subtext=f"Peak {peak_mem:.0f} / {cap.total_memory_gb:.0f} GB allocated",
            color=COLOR_PALETTE.chart_moss,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # Row 3: Workload Distribution + Scheduler Performance Summary
    col_dist, col_perf = st.columns([4, 8])
    urgent_count = sum(1 for j in res.jobs if j.is_urgent)
    flexible_count = sum(1 for j in res.jobs if j.is_flexible)

    with col_dist:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Workload Distribution</div>
                <div class="eco-card-subtitle">Urgent vs Flexible task split</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        donut = go.Figure(
            go.Pie(
                labels=["Flexible", "Urgent"],
                values=[flexible_count, urgent_count],
                hole=0.62,
                marker_colors=[COLOR_PALETTE.chart_forest, COLOR_PALETTE.chart_lime],
                textinfo="percent",
            )
        )
        donut.update_layout(
            annotations=[
                {
                    "text": f"<b>{total_jobs}</b><br>Total",
                    "x": 0.5,
                    "y": 0.5,
                    "font_size": 14,
                    "showarrow": False,
                }
            ],
            legend={"orientation": "h", "y": -0.1},
        )
        apply_ecosync_plotly_theme(donut, height=250)
        st.plotly_chart(donut, use_container_width=True)

    with col_perf:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="eco-card-title">Scheduler Performance Summary</div>
                        <div class="eco-card-subtitle">Actual synthetic comparison on identical workloads & constraints</div>
                    </div>
                    <span class="eco-pill-synthetic">Identical Inputs</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if session.comparison_report and "FCFS_Baseline" in session.comparison_report.metrics and "EcoSync_MultiObjective" in session.comparison_report.metrics:
            fcfs_m = session.comparison_report.metrics["FCFS_Baseline"]
            eco_m = session.comparison_report.metrics["EcoSync_MultiObjective"]
            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown(
                    f"""
                    <div style="background:#F2F4EF;border:1px solid #DCE5DB;border-radius:12px;padding:14px;">
                        <div style="display:flex;justify-content:space-between;margin-bottom:8px;">
                            <strong>FCFS Baseline</strong>
                            <span class="eco-pill-timestamp">Baseline</span>
                        </div>
                        <div style="font-size:13px;line-height:22px;">
                            Avg Wait: <strong class="eco-mono">{fcfs_m.average_waiting_slots:.2f} slots</strong><br/>
                            Carbon Emissions: <strong class="eco-mono">{fcfs_m.total_carbon_kg:.2f} kg CO₂e</strong><br/>
                            Electricity Cost: <strong class="eco-mono">{fcfs_m.total_electricity_cost:.2f}</strong><br/>
                            Completed: <strong class="eco-mono">{fcfs_m.completed_jobs}/{fcfs_m.total_jobs}</strong>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c_right:
                st.markdown(
                    f"""
                    <div style="background:#EEF8D6;border:1px solid #C6DF8A;border-radius:12px;padding:14px;">
                        <div style="display:flex;justify-content:space-between;margin-bottom:8px;">
                            <strong>EcoSync AI Engine</strong>
                            <span class="eco-badge eco-badge-lime">Multi-Objective</span>
                        </div>
                        <div style="font-size:13px;line-height:22px;">
                            Avg Wait: <strong class="eco-mono">{eco_m.average_waiting_slots:.2f} slots</strong><br/>
                            Carbon Emissions: <strong class="eco-mono">{eco_m.total_carbon_kg:.2f} kg CO₂e</strong><br/>
                            Electricity Cost: <strong class="eco-mono">{eco_m.total_electricity_cost:.2f}</strong><br/>
                            Completed: <strong class="eco-mono">{eco_m.completed_jobs}/{eco_m.total_jobs}</strong>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info(
                f"Single-scheduler mode active ({session.primary_scheduler_name}). "
                "Run in Comparison mode in Simulation Lab to view FCFS vs EcoSync side-by-side."
            )

    # Row 4: Recent Simulation Activity Table + "View Full Log ->" navigation
    act_left, act_right = st.columns([9, 3])
    with act_left:
        st.markdown(
            """
            <div class="eco-card-title">Recent Simulation Activity</div>
            <div class="eco-card-subtitle">Actual scheduled and rejected workload outcomes from the latest run</div>
            """,
            unsafe_allow_html=True,
        )
    with act_right:
        if st.button("View Full Log →", key="overview_view_full_log", use_container_width=True):
            st.session_state["active_page"] = "reports_history"
            st.rerun()
    activity_rows = []
    for job in res.jobs[:8]:
        activity_rows.append(
            {
                "Job ID": job.job_id,
                "Workload Type": job.workload_type.value.replace("_", " ").title(),
                "Class": "Urgent" if job.is_urgent else "Flexible",
                "GPUs": job.compute.gpu_count,
                "Start Slot": job.assigned_start_slot if job.assigned_start_slot is not None else "—",
                "Optimisation Action": explain_job_decision(job, session.environment),
                "Simulated Status": job.status.value.title(),
            }
        )
    st.dataframe(activity_rows, use_container_width=True, hide_index=True)
