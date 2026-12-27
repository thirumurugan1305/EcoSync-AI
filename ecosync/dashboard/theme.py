"""Visual design system tokens for EcoSync AI (M3 Light-Mode Specification).

Derived directly from design_reference/final_design/ecosync_ai_design_system.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ColorPalette:
    """Authoritative EcoSync AI light-mode colour palette."""

    primary: str = "#004526"
    primary_container: str = "#1B5E3A"
    on_primary: str = "#FFFFFF"
    sidebar: str = "#183D28"
    on_sidebar: str = "#F2F7F3"
    sidebar_muted: str = "#C8DED0"
    sidebar_hover: str = "#224E35"
    accent: str = "#B8E635"
    on_accent: str = "#122B1C"
    accent_soft: str = "#EEF8D6"
    on_accent_soft: str = "#1A3309"
    background: str = "#F8FAF4"
    surface: str = "#F8FAF4"
    card_surface: str = "#FFFFFF"
    surface_low: str = "#F2F4EF"
    surface_container: str = "#ECEFE9"
    border_sage: str = "#DCE5DB"
    outline_variant: str = "#C0C9BF"
    text_primary: str = "#191C19"
    text_muted: str = "#404942"
    outline: str = "#707971"
    success: str = "#15803D"
    success_container: str = "#DCFCE7"
    on_success_container: str = "#14532D"
    warning: str = "#B45309"
    warning_container: str = "#FEF3C7"
    on_warning_container: str = "#78350F"
    info: str = "#0369A1"
    info_container: str = "#E0F2FE"
    on_info_container: str = "#0C4A6E"
    error: str = "#BA1A1A"
    error_container: str = "#FFDAD6"
    on_error_container: str = "#93000A"
    chart_forest: str = "#1B5E3A"
    chart_sage: str = "#44845C"
    chart_moss: str = "#78B98E"
    chart_lime: str = "#B8E635"
    chart_slate: str = "#64748B"
    chart_coral: str = "#E05248"


COLOR_PALETTE = ColorPalette()

TYPOGRAPHY: Dict[str, str] = {
    "font_family_heading": "'Mulish', 'Segoe UI', system-ui, sans-serif",
    "font_family_body": "'Instrument Sans', 'Segoe UI', system-ui, sans-serif",
    "font_family_mono": "'Spline Sans Mono', 'Cascadia Code', Consolas, monospace",
    "display_lg": "32px",
    "headline_lg": "22px",
    "headline_md": "18px",
    "title_md": "15px",
    "body_md": "14px",
    "body_sm": "12px",
    "label_lg": "13px",
    "label_sm": "12px",
    "mono_sm": "12px",
}

SPACING: Dict[str, str] = {
    "xs": "4px",
    "sm": "8px",
    "md": "16px",
    "lg": "24px",
    "xl": "32px",
    "card_radius": "16px",
    "inner_radius": "12px",
    "input_radius": "8px",
    "pill_radius": "9999px",
    "sidebar_width": "240px",
    "header_height": "72px",
}

STATUS_TOKENS: Dict[str, Dict[str, str]] = {
    "urgent": {
        "label": "Urgent",
        "color": COLOR_PALETTE.error,
        "bg": COLOR_PALETTE.error_container,
    },
    "flexible": {
        "label": "Flexible",
        "color": COLOR_PALETTE.success,
        "bg": COLOR_PALETTE.success_container,
    },
    "completed": {
        "label": "Completed",
        "color": COLOR_PALETTE.on_success_container,
        "bg": COLOR_PALETTE.success_container,
    },
    "running": {
        "label": "Running",
        "color": COLOR_PALETTE.on_info_container,
        "bg": COLOR_PALETTE.info_container,
    },
    "deferred": {
        "label": "Deferred",
        "color": COLOR_PALETTE.on_warning_container,
        "bg": COLOR_PALETTE.warning_container,
    },
    "rejected": {
        "label": "Rejected",
        "color": COLOR_PALETTE.on_error_container,
        "bg": COLOR_PALETTE.error_container,
    },
}

PLOTLY_LAYOUT_DEFAULTS: Dict[str, object] = {
    "paper_bgcolor": COLOR_PALETTE.card_surface,
    "plot_bgcolor": COLOR_PALETTE.surface_low,
    "font": {
        "family": TYPOGRAPHY["font_family_body"],
        "color": COLOR_PALETTE.text_primary,
        "size": 12,
    },
    "colorway": [
        COLOR_PALETTE.chart_forest,
        COLOR_PALETTE.chart_lime,
        COLOR_PALETTE.chart_sage,
        COLOR_PALETTE.chart_moss,
        COLOR_PALETTE.chart_slate,
        COLOR_PALETTE.chart_coral,
    ],
    "xaxis": {
        "gridcolor": COLOR_PALETTE.border_sage,
        "zerolinecolor": COLOR_PALETTE.border_sage,
        "linecolor": COLOR_PALETTE.outline_variant,
    },
    "yaxis": {
        "gridcolor": COLOR_PALETTE.border_sage,
        "zerolinecolor": COLOR_PALETTE.border_sage,
        "linecolor": COLOR_PALETTE.outline_variant,
    },
    "margin": {"l": 48, "r": 20, "t": 36, "b": 40},
}
