"""Page 2: Workload Management (reference: workload_mgmt.png)."""

from __future__ import annotations

import streamlit as st

from ecosync.dashboard.components import render_kpi_card, render_progress_bar
from ecosync.dashboard.services import (
    DashboardSessionData,
    build_workload_dataframe,
)
from ecosync.dashboard.theme import COLOR_PALETTE
from ecosync.workloads import WorkloadStatus


def render_workload_mgmt_page(session: DashboardSessionData) -> None:
    """Render Page 2: Workload Management with search, filters, and job details."""
    res = session.primary_result
    total = len(res.jobs)
    urgent = sum(1 for j in res.jobs if j.is_urgent)
    flexible = sum(1 for j in res.jobs if j.is_flexible)
    completed = len(res.completed_jobs)
    rejected = len(res.rejected_jobs)
    other = max(0, total - completed - rejected)

    # Row 1: 4 KPI Cards + Workload Status Distribution
    c1, c2, c3, c4, c5 = st.columns([2, 2, 2, 2, 4])
    with c1:
        render_kpi_card("Total Workloads", f"{total:,}", subtitle="Synthetic queue")
    with c2:
        render_kpi_card("Urgent Workloads", f"{urgent:,}", subtitle="Strict SLA bound")
    with c3:
        render_kpi_card("Flexible Workloads", f"{flexible:,}", subtitle="Shiftable window")
    with c4:
        comp_pct = (completed / total * 100.0) if total > 0 else 0.0
        render_kpi_card("Completed", f"{completed:,}", subtitle=f"{comp_pct:.1f}% finished")
    with c5:
        st.markdown(
            f"""
            <div class="eco-card" style="margin-bottom:0;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                    <span class="eco-card-title" style="font-size:14px;">Workload Status Distribution</span>
                    <span class="eco-mono">{total} total</span>
                </div>
            """,
            unsafe_allow_html=True,
        )
        render_progress_bar(
            f"Completed ({completed})",
            f"{(completed / total * 100.0) if total else 0.0:.1f}%",
            (completed / total * 100.0) if total else 0.0,
            color=COLOR_PALETTE.success,
        )
        render_progress_bar(
            f"Rejected ({rejected})",
            f"{(rejected / total * 100.0) if total else 0.0:.1f}%",
            (rejected / total * 100.0) if total else 0.0,
            color=COLOR_PALETTE.error,
        )
        if other > 0:
            render_progress_bar(
                f"Other ({other})",
                f"{(other / total * 100.0) if total else 0.0:.1f}%",
                (other / total * 100.0) if total else 0.0,
                color=COLOR_PALETTE.info,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 2: Urgent vs Flexible Policy Callouts
    p_left, p_right = st.columns(2)
    with p_left:
        st.markdown(
            """
            <div class="eco-callout-urgent">
                <div style="font-weight:700;font-size:14px;color:#93000A;margin-bottom:4px;">
                    ! Urgent Workload Policy
                </div>
                <div style="font-size:12px;color:#404942;">
                    Dispatched immediately on arrival (earliest feasible slot) to protect tight latency and SLA deadlines. Never delayed for sustainability scores.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with p_right:
        st.markdown(
            """
            <div class="eco-callout-flexible">
                <div style="font-weight:700;font-size:14px;color:#122B1C;margin-bottom:4px;">
                    🕒 Flexible Workload Policy
                </div>
                <div style="font-size:12px;color:#404942;">
                    Shifted within [arrival_slot, deadline_slot] toward lower-carbon, lower-cost, and lower cooling-water slots without violating capacity or deadlines.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 3: Search & Filters + Table + Details Panel
    f1, f2, f3, f4, f5 = st.columns([3, 2, 2, 2, 2])
    with f1:
        search_q = st.text_input(
            "Search Workload ID or Type",
            placeholder="e.g., JOB-0001 or Training",
            key="wl_search",
        )
    with f2:
        class_filter = st.selectbox(
            "Classification",
            ["All", "Urgent", "Flexible"],
            key="wl_class_filter",
        )
    with f3:
        all_types = sorted({j.workload_type.value.replace("_", " ").title() for j in res.jobs})
        type_filter = st.selectbox("Workload Type", ["All", *all_types], key="wl_type_filter")
    with f4:
        all_priorities = sorted({j.priority.value.title() for j in res.jobs})
        priority_filter = st.selectbox(
            "Priority", ["All", *all_priorities], key="wl_priority_filter"
        )
    with f5:
        all_statuses = sorted({j.status.value.title() for j in res.jobs})
        status_filter = st.selectbox(
            "Status", ["All", *all_statuses], key="wl_status_filter"
        )

    df = build_workload_dataframe(
        result=res,
        environment=session.environment,
        search_query=search_q,
        class_filter=class_filter,
        type_filter=type_filter,
        priority_filter=priority_filter,
        status_filter=status_filter,
    )

    col_table, col_detail = st.columns([8, 4])
    with col_table:
        if df.empty:
            st.info("No workloads match the selected filters.")
        else:
            display_cols = [
                "job_id",
                "workload_name",
                "workload_type",
                "priority",
                "classification",
                "arrival_slot",
                "deadline_slot",
                "gpus",
                "memory_gb",
                "duration_minutes",
                "status",
            ]
            st.dataframe(
                df[display_cols],
                use_container_width=True,
                hide_index=True,
                height=380,
            )

    with col_detail:
        if df.empty:
            st.markdown(
                """
                <div class="eco-card">
                    <div class="eco-card-title">Workload Details</div>
                    <div class="eco-card-subtitle">Select a matching workload to inspect its telemetry.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            selected_id = st.selectbox(
                "Inspect Workload",
                options=df["job_id"].tolist(),
                key="wl_detail_select",
            )
            row = df[df["job_id"] == selected_id].iloc[0]
            badge_cls = (
                "eco-badge-completed"
                if row["status"] == WorkloadStatus.COMPLETED.value.title()
                else "eco-badge-rejected"
            )
            st.markdown(
                f"""
                <div class="eco-card" style="box-sizing:border-box;">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
                        <div style="min-width:0;">
                            <div class="eco-mono" style="color:#1B5E3A;font-weight:700;">{row['job_id']}</div>
                            <div class="eco-card-title">{row['workload_name']}</div>
                        </div>
                        <span class="eco-badge {badge_cls}" style="flex-shrink:0;">{row['status']}</span>
                    </div>
                    <div style="background:#F2F4EF;border-radius:12px;padding:12px;font-size:13px;line-height:22px;">
                        <div><strong>Classification:</strong> {row['classification']} ({row['priority']})</div>
                        <div><strong>Type:</strong> {row['workload_type']}</div>
                        <div><strong>Compute:</strong> <span class="eco-mono">{row['gpus']} GPUs · {row['cpu_cores']} CPUs · {row['memory_gb']:.0f} GB</span></div>
                        <div><strong>Window:</strong> <span class="eco-mono">Arrival {row['arrival_slot']} → Deadline {row['deadline_slot']}</span></div>
                        <div><strong>Scheduled Start:</strong> <span class="eco-mono">{row['assigned_start_slot'] if row['assigned_start_slot'] is not None else 'Not Scheduled'}</span></div>
                        <div><strong>Runtime:</strong> <span class="eco-mono">{row['duration_minutes']} min ({row['duration_slots']} slots)</span></div>
                    </div>
                    <div style="background:#EEF8D6;border:1px solid #D3E6A8;border-radius:12px;padding:12px;margin-top:10px;font-size:12px;color:#122B1C;">
                        <strong>Scheduler Decision Rationale</strong><br/>
                        {row['rationale']}
                    </div>
                    <div style="display:flex;justify-content:space-between;margin-top:12px;font-size:12px;color:#404942;">
                        <span>Power: <strong class="eco-mono">{row['power_kw']:.2f} kW</strong></span>
                        <span>Est. Energy: <strong class="eco-mono">{row['energy_kwh']:.2f} kWh</strong></span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
