"""Sustainability dimension contracts for M2/M3 integration.

EcoSync AI evaluates five operational and sustainability dimensions:
1. Electricity consumption (kWh)
2. Cooling-water consumption (L)
3. Carbon emissions (kgCO2eq)
4. Computing efficiency (utilization / throughput)
5. Operational cost (currency units)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from ecosync.simulation.models import SimulationResult


class SustainabilityDimensions(BaseModel):
    """Container for the five EcoSync AI sustainability and operational metrics."""

    electricity_kwh: float = Field(default=0.0, ge=0.0)
    cooling_water_liters: float = Field(default=0.0, ge=0.0)
    carbon_emissions_kg: float = Field(default=0.0, ge=0.0)
    compute_efficiency_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    operational_cost: float = Field(default=0.0, ge=0.0)


class SustainabilityEvaluator(ABC):
    """Abstract evaluator to be implemented in M2/M3."""

    @abstractmethod
    def evaluate(self, result: "SimulationResult") -> SustainabilityDimensions:
        """Compute the five sustainability metrics from a simulation run."""
