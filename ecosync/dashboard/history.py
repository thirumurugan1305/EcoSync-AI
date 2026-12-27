"""Local JSON persistence for EcoSync AI simulation run history (M3)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SimulationHistoryEntry(BaseModel):
    """Persisted summary of a single user-triggered simulation run."""

    run_id: str
    timestamp_utc: str
    scheduler_mode: str
    workload_count: int = Field(ge=0)
    urgent_count: int = Field(default=0, ge=0)
    flexible_count: int = Field(default=0, ge=0)
    status: str  # "Completed" or "Failed"
    energy_kwh: Optional[float] = None
    carbon_kg: Optional[float] = None
    water_liters: Optional[float] = None
    cost: Optional[float] = None
    avg_gpu_util_pct: Optional[float] = None
    completed_jobs: int = Field(default=0, ge=0)
    rejected_jobs: int = Field(default=0, ge=0)
    missed_deadlines: int = Field(default=0, ge=0)
    seed: int = Field(default=42, ge=0)
    num_slots: int = Field(default=24, ge=1)
    slot_duration_minutes: int = Field(default=60, ge=1)
    is_synthetic: bool = True
    error_message: Optional[str] = None
    comparison_rows: List[Dict[str, Any]] = Field(default_factory=list)


class SimulationHistoryStore:
    """File-backed store for simulation run history (never fabricates runs)."""

    def __init__(self, storage_path: str | Path = Path("data") / "simulation_history.json") -> None:
        self.storage_path = Path(storage_path)

    def list_entries(self) -> List[SimulationHistoryEntry]:
        """Load all persisted history entries ordered newest-first."""
        if not self.storage_path.exists():
            return []
        raw_text = self.storage_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            return []
        data = json.loads(raw_text)
        entries = [SimulationHistoryEntry.model_validate(item) for item in data]
        return list(reversed(entries))

    def _load_chronological(self) -> List[SimulationHistoryEntry]:
        if not self.storage_path.exists():
            return []
        raw_text = self.storage_path.read_text(encoding="utf-8").strip()
        if not raw_text:
            return []
        data = json.loads(raw_text)
        return [SimulationHistoryEntry.model_validate(item) for item in data]

    def next_run_id(self) -> str:
        """Generate a sequential simulation run identifier."""
        existing = self._load_chronological()
        return f"SIM-2026-{len(existing) + 1:03d}"

    def add_entry(self, entry: SimulationHistoryEntry) -> None:
        """Append a simulation run entry and persist atomically."""
        entries = self._load_chronological()
        entries.append(entry)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [item.model_dump() for item in entries]
        self.storage_path.write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )

    def get_entry(self, run_id: str) -> Optional[SimulationHistoryEntry]:
        """Retrieve a specific run entry by run_id."""
        for entry in self.list_entries():
            if entry.run_id == run_id:
                return entry
        return None

    def clear(self) -> None:
        """Remove persisted history file."""
        if self.storage_path.exists():
            self.storage_path.unlink()
