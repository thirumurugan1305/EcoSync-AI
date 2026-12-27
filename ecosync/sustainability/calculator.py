"""Sustainability and operational metric calculations for EcoSync AI (M2).

All calculations operate on M1's synthetic environmental and workload models.
Energy (kWh) is computed from power (kW) * slot_duration_hours.
Carbon emissions (kg CO2e) = energy_kwh * (grid_carbon_intensity_gco2_per_kwh / 1000).
Cooling water (L) = energy_kwh * cooling_water_factor_l_per_kwh (synthetic WUE model).
"""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from ecosync.environment.models import TimeSlotEnvironment
from ecosync.simulation.models import SimulationResult
from ecosync.sustainability.base import SustainabilityDimensions, SustainabilityEvaluator


def calculate_slot_energy_kwh(power_kw: float, slot_duration_hours: float) -> float:
    """Convert average power draw (kW) over a slot duration (hours) into energy (kWh)."""
    if power_kw < 0.0:
        raise ValueError("power_kw must be non-negative.")
    if slot_duration_hours <= 0.0:
        raise ValueError("slot_duration_hours must be positive.")
    return power_kw * slot_duration_hours


def calculate_carbon_emissions_kg(
    energy_kwh: float, grid_carbon_intensity_gco2_per_kwh: float
) -> float:
    """Calculate carbon emissions in kg CO2e from energy (kWh) and grid intensity (gCO2/kWh)."""
    if energy_kwh < 0.0 or grid_carbon_intensity_gco2_per_kwh < 0.0:
        raise ValueError("energy_kwh and grid_carbon_intensity must be non-negative.")
    return energy_kwh * (grid_carbon_intensity_gco2_per_kwh / 1000.0)


def calculate_cooling_water_liters(
    energy_kwh: float, cooling_water_factor_l_per_kwh: float
) -> float:
    """Estimate cooling-water consumption (L) using the synthetic WUE factor (L/kWh)."""
    if energy_kwh < 0.0 or cooling_water_factor_l_per_kwh < 0.0:
        raise ValueError("energy_kwh and cooling_water_factor_l_per_kwh must be non-negative.")
    return energy_kwh * cooling_water_factor_l_per_kwh


def calculate_electricity_cost(
    energy_kwh: float, electricity_price_per_kwh: float
) -> float:
    """Calculate electricity cost in configured currency units."""
    if energy_kwh < 0.0 or electricity_price_per_kwh < 0.0:
        raise ValueError("energy_kwh and electricity_price_per_kwh must be non-negative.")
    return energy_kwh * electricity_price_per_kwh


def evaluate_slot_impacts(
    power_kw: float,
    slot_duration_hours: float,
    env: TimeSlotEnvironment,
) -> tuple[float, float, float, float]:
    """Return (energy_kwh, carbon_kg, water_liters, cost) for a single slot."""
    energy_kwh = calculate_slot_energy_kwh(power_kw, slot_duration_hours)
    carbon_kg = calculate_carbon_emissions_kg(
        energy_kwh, env.grid_carbon_intensity_gco2_per_kwh
    )
    water_liters = calculate_cooling_water_liters(
        energy_kwh, env.cooling_water_factor_l_per_kwh
    )
    cost = calculate_electricity_cost(energy_kwh, env.electricity_price_per_kwh)
    return energy_kwh, carbon_kg, water_liters, cost


class DetailedSustainabilityReport(BaseModel):
    """Extended operational and sustainability metrics for M2/M3 comparisons."""

    dimensions: SustainabilityDimensions
    average_power_kw: float = Field(ge=0.0)
    peak_power_kw: float = Field(ge=0.0)
    avg_gpu_utilization_pct: float = Field(ge=0.0, le=100.0)
    avg_cpu_utilization_pct: float = Field(ge=0.0, le=100.0)
    is_synthetic: bool = Field(default=True)


class DefaultSustainabilityEvaluator(SustainabilityEvaluator):
    """Concrete evaluator computing all five EcoSync sustainability dimensions."""

    def evaluate_detailed(self, result: SimulationResult) -> DetailedSustainabilityReport:
        """Compute both core five-dimension metrics and hardware/power breakdowns."""
        slot_hours = result.simulation_config.slot_duration_hours
        slots = result.slot_states

        if not slots:
            return DetailedSustainabilityReport(
                dimensions=SustainabilityDimensions(),
                average_power_kw=0.0,
                peak_power_kw=0.0,
                avg_gpu_utilization_pct=0.0,
                avg_cpu_utilization_pct=0.0,
                is_synthetic=True,
            )

        total_energy_kwh = 0.0
        total_carbon_kg = 0.0
        total_water_liters = 0.0
        total_cost = 0.0
        total_power_kw = 0.0
        peak_power_kw = 0.0
        gpu_utils: List[float] = []
        cpu_utils: List[float] = []

        for slot in slots:
            energy_kwh, carbon_kg, water_l, cost = evaluate_slot_impacts(
                power_kw=slot.used_power_kw,
                slot_duration_hours=slot_hours,
                env=slot.environment,
            )
            total_energy_kwh += energy_kwh
            total_carbon_kg += carbon_kg
            total_water_liters += water_l
            total_cost += cost
            total_power_kw += slot.used_power_kw
            peak_power_kw = max(peak_power_kw, slot.used_power_kw)

            if result.capacity.total_gpus > 0:
                gpu_utils.append((slot.used_gpus / result.capacity.total_gpus) * 100.0)
            else:
                gpu_utils.append(0.0)

            cpu_utils.append((slot.used_cpu_cores / result.capacity.total_cpu_cores) * 100.0)

        num_slots = len(slots)
        avg_power = total_power_kw / num_slots
        avg_gpu_pct = sum(gpu_utils) / num_slots
        avg_cpu_pct = sum(cpu_utils) / num_slots

        if result.capacity.total_gpus > 0:
            compute_eff_pct = 0.7 * avg_gpu_pct + 0.3 * avg_cpu_pct
        else:
            compute_eff_pct = avg_cpu_pct

        dimensions = SustainabilityDimensions(
            electricity_kwh=round(total_energy_kwh, 4),
            cooling_water_liters=round(total_water_liters, 4),
            carbon_emissions_kg=round(total_carbon_kg, 4),
            compute_efficiency_pct=round(min(100.0, max(0.0, compute_eff_pct)), 2),
            operational_cost=round(total_cost, 4),
        )

        return DetailedSustainabilityReport(
            dimensions=dimensions,
            average_power_kw=round(avg_power, 4),
            peak_power_kw=round(peak_power_kw, 4),
            avg_gpu_utilization_pct=round(avg_gpu_pct, 2),
            avg_cpu_utilization_pct=round(avg_cpu_pct, 2),
            is_synthetic=all(s.environment.is_synthetic for s in slots),
        )

    def evaluate(self, result: SimulationResult) -> SustainabilityDimensions:
        """Compute the five sustainability metrics from a simulation run."""
        return self.evaluate_detailed(result).dimensions
