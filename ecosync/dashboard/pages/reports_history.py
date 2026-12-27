"""Page 7: Reports & History (reference: report_history.png)."""

from __future__ import annotations

import json

import streamlit as st

from ecosync.dashboard.components import render_kpi_card
from ecosync.dashboard.history import SimulationHistoryStore
from ecosync.dashboard.services import export_history_csv, export_run_report_csv


def render_reports_history_page(history_store: SimulationHistoryStore) -> None:
    """Render Page 7: Local simulation run history and CSV/JSON exports."""
    entries = history_store.list_entries()
    total = len(entries)
    completed = sum(1 for e in entries if e.status == "Completed")
    failed = sum(1 for e in entries if e.status == "Failed")
    recent = min(total, 10)
    success_rate = (completed / total * 100.0) if total > 0 else 0.0

    # Row 1: 4 KPI Cards
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Total Simulation Runs", f"{total}", subtitle="Archived local runs")
    with c2:
        render_kpi_card("Recent Runs", f"{recent}", subtitle="Latest persisted experiments")
    with c3:
        render_kpi_card(
            "Completed Runs",
            f"{completed}",
            subtitle=f"{success_rate:.1f}% execution success",
        )
    with c4:
        render_kpi_card("Failed Runs", f"{failed}", subtitle="Validation / capacity errors")

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    if not entries:
        st.info(
            "No simulation runs have been persisted yet. Execute a run in Simulation Lab to populate local history."
        )
        return

    # Row 2: History Header + Export Summary CSV
    h_left, h_right = st.columns([8, 4])
    with h_left:
        st.markdown(
            """
            <div class="eco-card-title">Simulation History & Exportable Reports</div>
            <div class="eco-card-subtitle">All records reflect actual locally executed synthetic simulations.</div>
            """,
            unsafe_allow_html=True,
        )
    with h_right:
        st.download_button(
            label="⬇ Export Summary CSV",
            data=export_history_csv(entries),
            file_name="ecosync_simulation_history.csv",
            mime="text/csv",
            use_container_width=True,
        )

    table_rows = [
        {
            "Simulation ID": e.run_id,
            "Date & Time": e.timestamp_utc,
            "Scheduler Mode": e.scheduler_mode,
            "Workloads": e.workload_count,
            "Status": e.status,
            "Energy (kWh)": f"{e.energy_kwh:.2f}" if e.energy_kwh is not None else "—",
            "Carbon (kg)": f"{e.carbon_kg:.2f}" if e.carbon_kg is not None else "—",
            "Seed": e.seed,
        }
        for e in entries
    ]
    st.dataframe(table_rows, use_container_width=True, hide_index=True)

    # Row 3: View / Export Individual Run
    selected_id = st.selectbox(
        "Inspect or Export Specific Run",
        options=[e.run_id for e in entries],
        key="history_select_run",
    )
    selected_entry = history_store.get_entry(selected_id)
    if selected_entry is not None:
        d1, d2 = st.columns([7, 5])
        with d1:
            if selected_entry.status == "Failed":
                st.error(f"Run {selected_entry.run_id} failed: {selected_entry.error_message}")
            elif selected_entry.comparison_rows:
                st.dataframe(
                    selected_entry.comparison_rows,
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.json(selected_entry.model_dump(exclude={"comparison_rows"}))
        with d2:
            st.download_button(
                label="⬇ Export Run CSV",
                data=export_run_report_csv(selected_entry),
                file_name=f"{selected_entry.run_id}_report.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.download_button(
                label="⬇ Export Run JSON",
                data=json.dumps(selected_entry.model_dump(), indent=2),
                file_name=f"{selected_entry.run_id}_report.json",
                mime="application/json",
                use_container_width=True,
            )
