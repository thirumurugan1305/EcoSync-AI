"""Page 5: Sustainability Analytics (reference: sustainability_analytics.png)."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

from ecosync.dashboard.components import apply_ecosync_plotly_theme, render_kpi_card
from ecosync.dashboard.services import (
    DashboardSessionData,
    build_slot_sustainability_series,
)
from ecosync.dashboard.theme import COLOR_PALETTE


def render_sustainability_analytics_page(session: DashboardSessionData) -> None:
    """Render Page 5: Environmental and operational sustainability analytics."""
    res = session.primary_result
    sust = session.primary_sustainability
    dims = sust.dimensions
    slot_df = build_slot_sustainability_series(res)

    # Row 1: 5 KPI Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            label="Energy Consumption",
            value=f"{dims.electricity_kwh:.2f}",
            unit="kWh",
            subtitle="Simulated electricity draw",
            featured=True,
        )
    with c2:
        render_kpi_card(
            label="Carbon Emissions",
            value=f"{dims.carbon_emissions_kg:.2f}",
            unit="kg CO₂e",
            subtitle="Synthetic grid intensity",
        )
    with c3:
        render_kpi_card(
            label="Water Consumption",
            value=f"{dims.cooling_water_liters:.2f}",
            unit="L",
            subtitle="Estimated synthetic WUE",
        )
    with c4:
        render_kpi_card(
            label="Compute Efficiency",
            value=f"{dims.compute_efficiency_pct:.1f}",
            unit="%",
            subtitle="Weighted GPU/CPU util",
        )
    with c5:
        render_kpi_card(
            label="Operational Cost",
            value=f"{dims.operational_cost:.2f}",
            unit="units",
            subtitle="Synthetic tariff model",
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 2: Energy Trend, Carbon Trend, Water Usage
    ch1, ch2, ch3 = st.columns(3)
    with ch1:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;">
                    <span class="eco-card-title">Energy Trend (kWh)</span>
                    <span class="eco-mono">Per Slot</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        fig_e = go.Figure(
            go.Scatter(
                x=slot_df["timestamp"],
                y=slot_df["energy_kwh"],
                mode="lines+markers",
                fill="tozeroy",
                line={"color": COLOR_PALETTE.chart_forest, "width": 2.5},
                fillcolor="rgba(27, 94, 58, 0.12)",
            )
        )
        fig_e.update_layout(xaxis_title="Slot", yaxis_title="Energy (kWh)")
        apply_ecosync_plotly_theme(fig_e, height=230)
        st.plotly_chart(fig_e, use_container_width=True)

    with ch2:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;">
                    <span class="eco-card-title">Carbon Trend (kg CO₂e)</span>
                    <span class="eco-mono">Grid Model</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        fig_c = go.Figure(
            go.Scatter(
                x=slot_df["timestamp"],
                y=slot_df["carbon_kg"],
                mode="lines+markers",
                fill="tozeroy",
                line={"color": COLOR_PALETTE.chart_sage, "width": 2.5},
                fillcolor="rgba(68, 132, 92, 0.12)",
            )
        )
        fig_c.update_layout(xaxis_title="Slot", yaxis_title="Carbon (kg CO₂e)")
        apply_ecosync_plotly_theme(fig_c, height=230)
        st.plotly_chart(fig_c, use_container_width=True)

    with ch3:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;">
                    <span class="eco-card-title">Water Usage (Litres)</span>
                    <span class="eco-mono">Est. Cooling WUE</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        fig_w = go.Figure(
            go.Bar(
                x=slot_df["timestamp"],
                y=slot_df["water_liters"],
                marker_color=COLOR_PALETTE.chart_moss,
            )
        )
        fig_w.update_layout(xaxis_title="Slot", yaxis_title="Water (L)")
        apply_ecosync_plotly_theme(fig_w, height=230)
        st.plotly_chart(fig_w, use_container_width=True)

    # Row 3: Resource Efficiency Analysis + Scheduler Sustainability Comparison
    b1, b2 = st.columns([5, 7])
    with b1:
        mean_wue = float(slot_df["wue_l_kwh"].mean()) if not slot_df.empty else 0.0
        st.markdown(
            f"""
            <div class="eco-card">
                <div class="eco-card-title">Resource Efficiency Analysis</div>
                <div class="eco-card-subtitle">Simulated cluster efficiency & synthetic environmental factors</div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;">
                    <span>Average GPU Utilisation</span>
                    <strong class="eco-mono">{sust.avg_gpu_utilization_pct:.2f}%</strong>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;">
                    <span>Average CPU Utilisation</span>
                    <strong class="eco-mono">{sust.avg_cpu_utilization_pct:.2f}%</strong>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;margin-bottom:8px;display:flex;justify-content:space-between;">
                    <span>Mean Synthetic WUE Factor</span>
                    <strong class="eco-mono">{mean_wue:.3f} L/kWh</strong>
                </div>
                <div style="background:#F2F4EF;border-radius:10px;padding:10px 12px;display:flex;justify-content:space-between;">
                    <span>Average / Peak Power</span>
                    <strong class="eco-mono">{sust.average_power_kw:.2f} / {sust.peak_power_kw:.2f} kW</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with b2:
        st.markdown(
            """
            <div class="eco-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div>
                        <div class="eco-card-title">Scheduler Sustainability Comparison</div>
                        <div class="eco-card-subtitle">Actual synthetic outputs (no real-world environmental savings claimed)</div>
                    </div>
                    <span class="eco-pill-synthetic">Synthetic Model</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if (
            session.comparison_report is not None
            and "FCFS_Baseline" in session.comparison_report.metrics
            and "EcoSync_MultiObjective" in session.comparison_report.metrics
        ):
            fcfs = session.comparison_report.metrics["FCFS_Baseline"]
            eco = session.comparison_report.metrics["EcoSync_MultiObjective"]
            rows = [
                {
                    "Impact Metric": "Simulated Electricity",
                    "FCFS Baseline": f"{fcfs.total_energy_kwh:.2f} kWh",
                    "EcoSync AI": f"{eco.total_energy_kwh:.2f} kWh",
                },
                {
                    "Impact Metric": "Simulated Carbon",
                    "FCFS Baseline": f"{fcfs.total_carbon_kg:.2f} kg CO₂e",
                    "EcoSync AI": f"{eco.total_carbon_kg:.2f} kg CO₂e",
                },
                {
                    "Impact Metric": "Estimated Cooling Water",
                    "FCFS Baseline": f"{fcfs.total_cooling_water_liters:.2f} L",
                    "EcoSync AI": f"{eco.total_cooling_water_liters:.2f} L",
                },
                {
                    "Impact Metric": "Simulated Electricity Cost",
                    "FCFS Baseline": f"{fcfs.total_electricity_cost:.2f} units",
                    "EcoSync AI": f"{eco.total_electricity_cost:.2f} units",
                },
            ]
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info(
                "Run Comparison mode in Simulation Lab to compare FCFS Baseline vs EcoSync AI sustainability metrics."
            )
