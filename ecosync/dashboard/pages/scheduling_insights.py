"""Page 4: Scheduling Insights (reference: scheduling_insights.png)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ecosync.dashboard.components import apply_ecosync_plotly_theme
from ecosync.dashboard.services import (
    DashboardSessionData,
    build_slot_sustainability_series,
    build_timeline_records,
    explain_job_decision,
)
from ecosync.dashboard.theme import COLOR_PALETTE


def render_scheduling_insights_page(session: DashboardSessionData) -> None:
    """Render Page 4: Scheduling timeline, slot rationales, and deadline margins."""
    res = session.primary_result
    timeline_df = build_timeline_records(res)
    slot_df = build_slot_sustainability_series(res)

    # Row 1: Simulated Scheduling Timeline
    st.markdown(
        """
        <div class="eco-card">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                <div>
                    <div class="eco-card-title">Simulated Scheduling Timeline & Execution Sequence</div>
                    <div class="eco-card-subtitle">Actual scheduled start-to-completion intervals; green shading marks lower-carbon slots</div>
                </div>
                <div style="font-size:12px;">
                    <span class="eco-badge eco-badge-urgent">● Urgent (Immediate)</span>
                    <span class="eco-badge eco-badge-flexible">● Flexible (Scheduled)</span>
                    <span class="eco-badge eco-badge-lime">● Low-Carbon Window</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if timeline_df.empty:
        st.info("No completed workloads to plot on the timeline.")
    else:
        top_jobs = timeline_df.head(20).iloc[::-1]
        color_map = {
            "Urgent (Immediate)": COLOR_PALETTE.chart_coral,
            "Flexible (Scheduled)": COLOR_PALETTE.chart_sage,
            "Flexible (Shifted)": COLOR_PALETTE.chart_forest,
        }
        fig = go.Figure()

        # Highlight low-carbon slots (below median synthetic grid carbon)
        median_carbon = float(slot_df["grid_carbon_gco2_kwh"].median())
        for _, s_row in slot_df.iterrows():
            if s_row["grid_carbon_gco2_kwh"] <= median_carbon:
                fig.add_vrect(
                    x0=s_row["slot_index"],
                    x1=s_row["slot_index"] + 1,
                    fillcolor="rgba(184, 230, 53, 0.16)",
                    layer="below",
                    line_width=0,
                )

        for _, row in top_jobs.iterrows():
            fig.add_trace(
                go.Bar(
                    x=[row["duration_slots"]],
                    y=[row["job_id"]],
                    base=row["start_slot"],
                    orientation="h",
                    marker_color=color_map.get(row["category"], COLOR_PALETTE.chart_forest),
                    name=row["category"],
                    showlegend=False,
                    hovertemplate=(
                        f"<b>{row['job_id']}</b> ({row['workload_type']})<br>"
                        f"Class: {row['category']}<br>"
                        f"Arrival: slot {row['arrival_slot']} | Start: slot {row['start_slot']} | "
                        f"End: slot {row['end_slot']} | Deadline: slot {row['deadline_slot']}<extra></extra>"
                    ),
                )
            )
        fig.update_layout(
            xaxis_title="Simulation Time Slot",
            yaxis_title="Workload ID",
            barmode="overlay",
            xaxis={"range": [0, res.simulation_config.num_slots]},
        )
        apply_ecosync_plotly_theme(fig, height=340)
        st.plotly_chart(fig, use_container_width=True)

    # Row 2: Urgent vs Flexible Rules + Decision Explanations + Deadline/Wait Analysis
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Urgent vs Flexible Scheduling</div>
                <div class="eco-card-subtitle">Dispatch rules by workload class</div>
                <div class="eco-callout-urgent" style="margin-bottom:10px;">
                    <div style="font-weight:700;font-size:13px;color:#93000A;">Urgent Scheduling</div>
                    <div style="font-size:12px;color:#404942;">Placed at the earliest feasible slot upon arrival; never deferred for sustainability.</div>
                </div>
                <div class="eco-callout-flexible">
                    <div style="font-weight:700;font-size:13px;color:#122B1C;">Flexible Scheduling</div>
                    <div style="font-size:12px;color:#404942;">Evaluates candidate windows within deadline slack and selects lowest multi-objective score.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Scheduling Decision Explanations</div>
                <div class="eco-card-subtitle">Actual placement rationales from latest run</div>
            """,
            unsafe_allow_html=True,
        )
        sample_jobs = sorted(
            res.jobs,
            key=lambda j: (0 if (j.is_flexible and j.assigned_start_slot and j.assigned_start_slot > j.arrival_slot) else 1, j.job_id),
        )[:4]
        for j in sample_jobs:
            st.markdown(
                f"""
                <div style="background:#F2F4EF;border-radius:10px;padding:8px 12px;margin-bottom:8px;font-size:12px;">
                    <strong class="eco-mono">{j.job_id}:</strong> {explain_job_decision(j, session.environment)}
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    with c3:
        urgent_waits = [
            j.assigned_start_slot - j.arrival_slot
            for j in res.completed_jobs
            if j.is_urgent and j.assigned_start_slot is not None
        ]
        flex_waits = [
            j.assigned_start_slot - j.arrival_slot
            for j in res.completed_jobs
            if j.is_flexible and j.assigned_start_slot is not None
        ]
        u_avg = sum(urgent_waits) / len(urgent_waits) if urgent_waits else 0.0
        f_avg = sum(flex_waits) / len(flex_waits) if flex_waits else 0.0
        misses = len(res.missed_deadline_jobs)
        total = len(res.jobs)
        miss_pct = (misses / total * 100.0) if total > 0 else 0.0

        st.markdown(
            f"""
            <div class="eco-card">
                <div class="eco-card-title">Deadline & Waiting-Time Analysis</div>
                <div class="eco-card-subtitle">Simulated SLA safety margin</div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;">
                    <span style="font-size:13px;">Urgent Avg Wait</span>
                    <strong class="eco-mono">{u_avg:.2f} slots</strong>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;">
                    <span style="font-size:13px;">Flexible Avg Wait (Intentional)</span>
                    <strong class="eco-mono">{f_avg:.2f} slots</strong>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;display:flex;justify-content:space-between;">
                    <span style="font-size:13px;">Simulated Deadline Misses</span>
                    <strong class="eco-mono">{miss_pct:.1f}% ({misses} / {total})</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Row 3: Time-Slot Utilisation + Simulated Resource Availability
    b1, b2 = st.columns([6, 6])
    with b1:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Time-Slot Utilisation</div>
                <div class="eco-card-subtitle">GPU utilisation % across simulated time-slot buckets</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        util_fig = go.Figure(
            go.Bar(
                x=slot_df["timestamp"],
                y=slot_df["gpu_util_pct"],
                marker_color=COLOR_PALETTE.chart_forest,
            )
        )
        util_fig.update_layout(xaxis_title="Time Slot", yaxis_title="GPU Util (%)")
        apply_ecosync_plotly_theme(util_fig, height=220)
        st.plotly_chart(util_fig, use_container_width=True)

    with b2:
        cap = res.capacity
        min_free_gpu = min((cap.total_gpus - s.used_gpus for s in res.slot_states), default=cap.total_gpus)
        min_free_cpu = min((cap.total_cpu_cores - s.used_cpu_cores for s in res.slot_states), default=cap.total_cpu_cores)
        min_free_mem = min((cap.total_memory_gb - s.used_memory_gb for s in res.slot_states), default=cap.total_memory_gb)
        st.markdown(
            f"""
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div class="eco-card-title">Simulated Resource Availability</div>
                    <span class="eco-badge eco-badge-completed">Peak Headroom</span>
                </div>
                <div class="eco-card-subtitle">Minimum remaining capacity observed at peak load slot</div>
                <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:8px;">
                    <div style="background:#F2F4EF;border-radius:10px;padding:12px;">
                        <div style="font-size:11px;color:#404942;">Available GPUs</div>
                        <div class="eco-mono" style="font-size:18px;font-weight:700;">{min_free_gpu} / {cap.total_gpus}</div>
                    </div>
                    <div style="background:#F2F4EF;border-radius:10px;padding:12px;">
                        <div style="font-size:11px;color:#404942;">Available CPUs</div>
                        <div class="eco-mono" style="font-size:18px;font-weight:700;">{min_free_cpu} / {cap.total_cpu_cores}</div>
                    </div>
                    <div style="background:#F2F4EF;border-radius:10px;padding:12px;">
                        <div style="font-size:11px;color:#404942;">Available RAM</div>
                        <div class="eco-mono" style="font-size:18px;font-weight:700;">{min_free_mem:.0f} GB</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
