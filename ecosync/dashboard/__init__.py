"""EcoSync AI UI/UX design system and dashboard foundation (M1).

The interactive Streamlit + Plotly dashboard will be implemented in M3.
"""

from ecosync.dashboard.layout import DashboardSection, UIStateType, get_dashboard_blueprint
from ecosync.dashboard.theme import (
    COLOR_PALETTE,
    PLOTLY_LAYOUT_DEFAULTS,
    SPACING,
    STATUS_TOKENS,
    TYPOGRAPHY,
    ColorPalette,
)

__all__ = [
    "COLOR_PALETTE",
    "ColorPalette",
    "DashboardSection",
    "PLOTLY_LAYOUT_DEFAULTS",
    "SPACING",
    "STATUS_TOKENS",
    "TYPOGRAPHY",
    "UIStateType",
    "get_dashboard_blueprint",
]
