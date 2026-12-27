"""Dashboard navigation blueprint and UI state contracts (M3)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import List


class UIStateType(str, Enum):
    """Standard UI states across all EcoSync AI dashboard views."""

    LOADING = "loading"
    EMPTY = "empty"
    ERROR = "error"
    READY = "ready"


@dataclass(frozen=True)
class DashboardSection:
    """Metadata describing one of the eight EcoSync AI dashboard pages."""

    section_id: str
    title: str
    nav_label: str
    icon: str
    description: str
    requires_scheduler_comparison: bool = False


def get_dashboard_blueprint() -> List[DashboardSection]:
    """Return the eight-page navigation blueprint matching the design reference."""
    return [
        DashboardSection(
            section_id="overview",
            title="Overview Dashboard",
            nav_label="Overview",
            icon="⊞",
            description="Latest synthetic simulation KPIs, execution curve, and resource load.",
            requires_scheduler_comparison=True,
        ),
        DashboardSection(
            section_id="workload_mgmt",
            title="Workload Management",
            nav_label="Workload Management",
            icon="⚙",
            description="Searchable queue, urgent/flexible policy, filters, and job details.",
            requires_scheduler_comparison=False,
        ),
        DashboardSection(
            section_id="scheduler_comparison",
            title="Scheduler Comparison",
            nav_label="Scheduler Comparison",
            icon="⇄",
            description="Fair FCFS Baseline vs EcoSync Multi-Objective comparison.",
            requires_scheduler_comparison=True,
        ),
        DashboardSection(
            section_id="scheduling_insights",
            title="Scheduling Insights",
            nav_label="Scheduling Insights",
            icon="📈",
            description="Simulated scheduling timeline, slot rationales, and deadline margins.",
            requires_scheduler_comparison=False,
        ),
        DashboardSection(
            section_id="sustainability_analytics",
            title="Sustainability Analytics",
            nav_label="Sustainability Analytics",
            icon="🌿",
            description="Energy, carbon, cooling-water, efficiency, and tariff breakdowns.",
            requires_scheduler_comparison=True,
        ),
        DashboardSection(
            section_id="simulation_lab",
            title="Simulation Lab",
            nav_label="Simulation Lab",
            icon="⚗",
            description="Interactive simulation configuration, execution, and output charts.",
            requires_scheduler_comparison=False,
        ),
        DashboardSection(
            section_id="reports_history",
            title="Reports & History",
            nav_label="Reports & History",
            icon="◷",
            description="Local simulation run history, inspection, and CSV/JSON exports.",
            requires_scheduler_comparison=False,
        ),
        DashboardSection(
            section_id="about_methodology",
            title="About & Methodology",
            nav_label="About & Methodology",
            icon="ⓘ",
            description="Objectives, five dimensions, architecture, and synthetic disclaimers.",
            requires_scheduler_comparison=False,
        ),
    ]
