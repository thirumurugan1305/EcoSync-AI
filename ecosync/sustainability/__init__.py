"""Sustainability calculation interfaces and evaluators."""

from ecosync.sustainability.base import SustainabilityDimensions, SustainabilityEvaluator
from ecosync.sustainability.calculator import (
    DefaultSustainabilityEvaluator,
    DetailedSustainabilityReport,
    calculate_carbon_emissions_kg,
    calculate_cooling_water_liters,
    calculate_electricity_cost,
    calculate_slot_energy_kwh,
    evaluate_slot_impacts,
)

__all__ = [
    "DefaultSustainabilityEvaluator",
    "DetailedSustainabilityReport",
    "SustainabilityDimensions",
    "SustainabilityEvaluator",
    "calculate_carbon_emissions_kg",
    "calculate_cooling_water_liters",
    "calculate_electricity_cost",
    "calculate_slot_energy_kwh",
    "evaluate_slot_impacts",
]
