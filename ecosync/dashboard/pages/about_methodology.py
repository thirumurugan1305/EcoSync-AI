"""Page 8: About & Methodology (reference: abt_methodology.png)."""

from __future__ import annotations

import streamlit as st


def render_about_methodology_page() -> None:
    """Render Page 8: Project objective, five dimensions, architecture, and disclaimers."""
    # Row 1: Intro (Featured), Objective, Problem Statement
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
            <div class="eco-card-featured" style="height:100%;">
                <div class="eco-card-title" style="color:#FFFFFF;">EcoSync AI Introduction</div>
                <div style="font-size:13px;color:#E2F0E6;line-height:20px;">
                    A simulation-based intelligent multi-objective workload scheduler for sustainable AI data centres, developed for HACKFORGE '27.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
            <div class="eco-card" style="height:100%;">
                <div class="eco-card-title">Project Objective</div>
                <div style="font-size:13px;color:#404942;line-height:20px;">
                    Compare traditional FCFS dispatching against multi-objective sustainability-aware scheduling under controlled, reproducible synthetic cluster traces.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
            <div class="eco-card" style="height:100%;">
                <div class="eco-card-title">Problem Statement</div>
                <div style="font-size:13px;color:#404942;line-height:20px;">
                    Standard schedulers dispatch jobs strictly on arrival without considering grid carbon intensity, cooling-water demand, or time-of-use electricity tariffs.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Row 2: Five Optimisation Dimensions
    st.markdown(
        """
        <div class="eco-card">
            <div class="eco-card-title">Five Optimisation Dimensions</div>
            <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-top:10px;">
                <div style="background:#F2F4EF;border-radius:12px;padding:12px;">
                    <div style="font-weight:700;color:#004526;font-size:13px;margin-bottom:4px;">1. Electricity</div>
                    <div style="font-size:12px;color:#404942;">Tracks kWh energy draw and enforces cluster kW power caps per slot.</div>
                </div>
                <div style="background:#F2F4EF;border-radius:12px;padding:12px;">
                    <div style="font-weight:700;color:#004526;font-size:13px;margin-bottom:4px;">2. Water</div>
                    <div style="font-size:12px;color:#404942;">Estimates cooling water (L) using synthetic WUE factors (L/kWh).</div>
                </div>
                <div style="background:#F2F4EF;border-radius:12px;padding:12px;">
                    <div style="font-weight:700;color:#004526;font-size:13px;margin-bottom:4px;">3. Carbon</div>
                    <div style="font-size:12px;color:#404942;">Targets lower simulated gCO₂e/kWh execution windows.</div>
                </div>
                <div style="background:#F2F4EF;border-radius:12px;padding:12px;">
                    <div style="font-weight:700;color:#004526;font-size:13px;margin-bottom:4px;">4. Compute Efficiency</div>
                    <div style="font-size:12px;color:#404942;">Balances GPU and CPU utilisation within hardware limits.</div>
                </div>
                <div style="background:#F2F4EF;border-radius:12px;padding:12px;">
                    <div style="font-weight:700;color:#004526;font-size:13px;margin-bottom:4px;">5. Operational Cost</div>
                    <div style="font-size:12px;color:#404942;">Minimises modelled electricity tariff spend across time slots.</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Row 3: System Architecture & Simulation Flow + Methodology, Stack & Limitations
    b1, b2 = st.columns([7, 5])
    with b1:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">System Architecture & Simulation Flow</div>
                <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:10px;background:#F2F4EF;border-radius:12px;padding:12px;margin:10px 0 12px 0;">
                    <div style="background:#FFFFFF;border:1px solid #DCE5DB;border-radius:10px;padding:10px;text-align:center;">
                        <div style="font-weight:700;font-size:12px;color:#004526;">1. Trace Generator</div>
                        <div style="font-size:11px;color:#404942;">Synthetic Jobs</div>
                    </div>
                    <div style="background:#FFFFFF;border:1px solid #DCE5DB;border-radius:10px;padding:10px;text-align:center;">
                        <div style="font-weight:700;font-size:12px;color:#004526;">2. Grid Signals</div>
                        <div style="font-size:11px;color:#404942;">Carbon, Price & WUE</div>
                    </div>
                    <div style="background:#EEF8D6;border:1px solid #004526;border-radius:10px;padding:10px;text-align:center;">
                        <div style="font-weight:700;font-size:12px;color:#122B1C;">3. EcoSync Core</div>
                        <div style="font-size:11px;color:#122B1C;">FCFS vs Multi-Obj</div>
                    </div>
                    <div style="background:#FFFFFF;border:1px solid #DCE5DB;border-radius:10px;padding:10px;text-align:center;">
                        <div style="font-weight:700;font-size:12px;color:#004526;">4. Telemetry Out</div>
                        <div style="font-size:11px;color:#404942;">Metrics & History</div>
                    </div>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;font-size:12px;color:#404942;">
                    <div><strong>FCFS Baseline:</strong> Dispatches workloads strictly in arrival order at the earliest feasible slot without environmental or tariff awareness.</div>
                    <div><strong>EcoSync Multi-Objective:</strong> Schedules urgent jobs immediately and shifts flexible jobs (ordered by deadline, slack, arrival, and ID) to minimise the combined 5-dimension score, using a per-job waiting penalty to discourage unnecessary deferral.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with b2:
        st.markdown(
            """
            <div class="eco-card">
                <div class="eco-card-title">Methodology, Stack & Limitations</div>
                <div style="font-size:12px;color:#404942;line-height:20px;">
                    <p><strong>Synthetic Data Disclaimer:</strong> All workloads, cluster capacities, electricity prices, carbon intensities, and WUE factors are synthetically generated (<code>SYNTHETIC_MODEL_DATA</code>). They do not represent actual Indian data-centre measurements.</p>
                    <p><strong>Waiting Penalty vs. Inter-Job Aging:</strong> The <code>starvation_aging_weight</code> parameter applies a per-job waiting/deferral penalty during candidate-slot scoring to discourage unnecessary future-slot deferral; it does not provide inter-job aging-based dispatch priority.</p>
                    <p><strong>Deadline & Resource Limits:</strong> Deadline enforcement prevents scheduling beyond a job's deadline, but does not guarantee completion when feasible cluster resources are unavailable.</p>
                    <p><strong>Technology Stack & Model Scope:</strong> Python 3.14, Pydantic v2, NumPy, Pandas, PyYAML, Streamlit, Plotly, and Pytest. EcoSync uses a constructive multi-objective heuristic (not a global MILP solver) and models cooling water via a synthetic WUE factor.</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
