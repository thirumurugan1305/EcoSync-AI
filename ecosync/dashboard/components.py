"""Reusable UI components for the EcoSync AI Streamlit dashboard (M3)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import plotly.graph_objects as go
import streamlit as st

from ecosync.dashboard.layout import get_dashboard_blueprint
from ecosync.dashboard.theme import COLOR_PALETTE, PLOTLY_LAYOUT_DEFAULTS


def load_dashboard_css() -> None:
    """Inject the EcoSync AI light-mode CSS stylesheet."""
    css_path = Path(__file__).parent / "styles.css"
    if css_path.exists():
        st.markdown(
            f"<style>{css_path.read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True,
        )


def render_sidebar(active_section_id: str, has_active_sim: bool) -> str:
    """Render the fixed 240px deep-forest sidebar and return the selected page ID."""
    with st.sidebar:
        st.markdown(
            """
            <div style="display:flex;align-items:center;gap:10px;padding:6px 4px 18px 4px;">
                <div style="width:34px;height:34px;border-radius:10px;background:#B8E635;color:#122B1C;
                            display:flex;align-items:center;justify-content:center;font-weight:800;font-size:16px;">
                    🌿
                </div>
                <div>
                    <div style="font-family:'Mulish',sans-serif;font-weight:800;font-size:15px;color:#F2F7F3;line-height:18px;">
                        EcoSync AI
                    </div>
                    <div style="font-size:11px;color:#C8DED0;">Simulation Suite</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected = active_section_id
        for section in get_dashboard_blueprint():
            is_active = section.section_id == active_section_id
            btn_type = "primary" if is_active else "secondary"
            if st.button(
                f"{section.icon}  {section.nav_label}",
                key=f"nav_{section.section_id}",
                type=btn_type,
                use_container_width=True,
            ):
                selected = section.section_id

        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        status_label = "⚡ Simulation Active" if has_active_sim else "○ Awaiting Simulation"
        st.markdown(
            f"""
            <div style="background:#224E35;border:1px solid #2E6445;border-radius:10px;
                        padding:8px 12px;display:flex;justify-content:space-between;align-items:center;
                        font-size:12px;color:#F2F7F3;">
                <span>{status_label}</span>
                <span class="eco-mono" style="color:#C8DED0;">M3</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    return selected


def render_header(title: str, timestamp_utc: Optional[str], seed: Optional[int] = None) -> None:
    """Render the 72px top header bar with synthetic-data and timestamp pills."""
    ts_text = f"Last Sim: {timestamp_utc}" if timestamp_utc else "No Simulation Run Yet"
    seed_html = f'<span class="eco-pill-timestamp">Seed: {seed}</span>' if seed is not None else ""
    html = (
        f'<div class="eco-topbar" role="banner">'
        f'<div class="eco-topbar-left">'
        f'<h1 class="eco-page-title">{title}</h1>'
        f'<span class="eco-pill-synthetic">● Simulated Synthetic Data</span>'
        f'<span class="eco-pill-timestamp">{ts_text}</span>'
        f"{seed_html}"
        f"</div>"
        f'<div class="eco-user-badge">'
        f'<span class="eco-avatar">EA</span>'
        f'<div>'
        f'<div style="font-size:12px;font-weight:700;color:#191C19;line-height:14px;">EcoSync Admin</div>'
        f'<div style="font-size:11px;color:#404942;line-height:13px;">Research Workspace</div>'
        f"</div>"
        f"</div>"
        f"</div>"
    )
    st.markdown(html, unsafe_allow_html=True)


def render_kpi_card(
    label: str,
    value: str,
    unit: str = "",
    subtitle: str = "",
    icon: str = "",
    featured: bool = False,
) -> None:
    """Render a standardized EcoSync KPI card (white or forest-green featured)."""
    cls = "eco-kpi-card featured" if featured else "eco-kpi-card"
    icon_html = f"<span>{icon}</span>" if icon else ""
    unit_html = f'<span class="eco-kpi-unit">{unit}</span>' if unit else ""
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="eco-kpi-label"><span>{label}</span>{icon_html}</div>
            <div class="eco-kpi-value">{value}{unit_html}</div>
            <div class="eco-kpi-sub">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_progress_bar(label: str, right_text: str, pct: float, subtext: str = "", color: str = COLOR_PALETTE.chart_forest) -> None:
    """Render a clean horizontal resource/status utilization bar."""
    clamped = max(0.0, min(100.0, pct))
    st.markdown(
        f"""
        <div style="background:#F2F4EF;border-radius:10px;padding:10px 14px;margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;font-size:13px;font-weight:600;color:#191C19;margin-bottom:6px;">
                <span>{label}</span>
                <span class="eco-mono">{right_text}</span>
            </div>
            <div style="width:100%;height:8px;background:#DCE5DB;border-radius:9999px;overflow:hidden;">
                <div style="width:{clamped:.1f}%;height:100%;background:{color};border-radius:9999px;"></div>
            </div>
            {f'<div style="font-size:11px;color:#404942;margin-top:5px;">{subtext}</div>' if subtext else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(
    title: str = "No Simulation Data Available",
    message: str = "Run a simulation in Simulation Lab (or click below to run the default synthetic batch) to populate this view.",
) -> bool:
    """Render a clean empty state and offer a 1-click default simulation trigger."""
    st.markdown(
        f"""
        <div class="eco-empty-state">
            <div style="font-family:'Mulish',sans-serif;font-size:18px;font-weight:700;color:#191C19;margin-bottom:6px;">
                {title}
            </div>
            <div style="font-size:13px;color:#404942;max-width:540px;margin:0 auto 14px auto;">
                {message}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_l, col_c, col_r = st.columns([2, 2, 2])
    with col_c:
        return st.button(
            "▶ Run Default Synthetic Simulation",
            type="primary",
            use_container_width=True,
        )


def apply_ecosync_plotly_theme(fig: go.Figure, height: int = 300) -> go.Figure:
    """Apply the EcoSync AI light-mode Plotly theme consistently."""
    fig.update_layout(
        template="plotly_white",
        paper_bgcolor=PLOTLY_LAYOUT_DEFAULTS["paper_bgcolor"],
        plot_bgcolor=PLOTLY_LAYOUT_DEFAULTS["plot_bgcolor"],
        font={"family": "Instrument Sans, Segoe UI, sans-serif", "color": "#191C19", "size": 12},
        colorway=PLOTLY_LAYOUT_DEFAULTS["colorway"],
        xaxis={
            "gridcolor": COLOR_PALETTE.border_sage,
            "zerolinecolor": COLOR_PALETTE.border_sage,
            "linecolor": COLOR_PALETTE.outline_variant,
            "tickfont": {"color": "#404942", "size": 11},
            "title_font": {"color": "#191C19", "size": 12},
        },
        yaxis={
            "gridcolor": COLOR_PALETTE.border_sage,
            "zerolinecolor": COLOR_PALETTE.border_sage,
            "linecolor": COLOR_PALETTE.outline_variant,
            "tickfont": {"color": "#404942", "size": 11},
            "title_font": {"color": "#191C19", "size": 12},
        },
        legend={"font": {"color": "#191C19", "size": 12}},
        margin=PLOTLY_LAYOUT_DEFAULTS["margin"],
        height=height,
    )
    return fig
