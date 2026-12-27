# EcoSync AI — Presentation Outline (12 Min Talk + 8 Min Q&A)

> **Note:** Replace `[Team Member Name — Role]` placeholders with your actual team details before presenting.

---

## Slide-by-Slide Outline

### Slide 1: Title & Team (0:45)
- **Title:** EcoSync AI — Multi-Objective Workload Scheduling for Sustainable AI Data Centres (HACKFORGE '27)
- **Team:** `[Team Member 1 — Role]`, `[Team Member 2 — Role]`, `[Team Member 3 — Role]`
- **Tagline:** Balancing compute deadlines with electricity, modelled cooling water, carbon, and cost in a reproducible simulation suite.

### Slide 2: Problem Statement (1:15)
- AI training and inference clusters experience time-varying grid carbon intensity, ambient cooling-water stress, and time-of-use electricity tariffs.
- Standard arrival-order schedulers (e.g., FCFS) ignore environmental and tariff signals, dispatching deferrable batch jobs during dirty or expensive intervals.

### Slide 3: Proposed Solution (1:00)
- **EcoSync AI** is a simulation-based scheduling prototype that classifies workloads into **Urgent** (immediate dispatch) and **Flexible** (deadline-bounded shifting) and compares **FCFS Baseline** against a **5-dimension Multi-Objective Heuristic**.

### Slide 4: System Architecture & Workflow (1:15)
```mermaid
flowchart LR
    A["1. Synthetic Workload Generator<br/>(Seeded Urgent & Flexible Jobs)"] --> C["3. SimulationEngine<br/>(Capacity & Horizon Checks)"]
    B["2. Synthetic Environment Series<br/>(Carbon, Price, Temp, WUE)"] --> C
    C --> D["FCFS Baseline Scheduler"]
    C --> E["EcoSync Multi-Objective Scheduler"]
    D --> F["4. Sustainability Evaluator<br/>(kWh, kgCO2e, L, Cost, Util)"]
    E --> F
    F --> G["5. Streamlit + Plotly Dashboard<br/>(8 Pages, History & CSV/JSON)"]
```

### Slide 5: Workload Classification (1:00)
- **Urgent:** `CRITICAL` or `HIGH` priority, or `slack_slots == 0` (`deadline_slot - arrival_slot - duration_slots == 0`). Scheduled at earliest feasible slot; never delayed for sustainability.
- **Flexible:** `MEDIUM` or `LOW` priority with positive slack. Eligible for shifting within `[arrival_slot, deadline_slot - duration_slots]`.

### Slide 6: Scheduling Methodology (1:30)
- **Inter-job ordering (Flexible):** `(deadline_slot, slack_slots, arrival_slot, job_id)` (EDF + least-slack first).
- **Minimised Candidate-Slot Score:**
  $$\text{Score}(t) = w_C \cdot \text{Carbon}(t) + w_W \cdot \text{Water}(t) + w_P \cdot \text{Power}(t) + w_E \cdot \text{Cost}(t) - w_U \cdot \text{Efficiency}(t) + w_A \cdot \text{WaitRatio}(t)$$
- Environmental metrics are min-max normalised to `[0, 1]`; `starvation_aging_weight * wait_ratio` is a **per-job waiting/deferral penalty** discouraging unnecessary deferral (not inter-job aging priority).

### Slide 7: Sustainability Calculations (1:00)
- $\text{Energy (kWh)} = \text{Power (kW)} \times \text{Duration (h)}$
- $\text{Carbon (kg CO}_2\text{e)} = \text{Energy (kWh)} \times \text{Grid Intensity (gCO}_2\text{e/kWh)} / 1000$
- $\text{Modelled Water (L)} = \text{Energy (kWh)} \times \text{Synthetic WUE Factor (L/kWh)}$
- $\text{Cost} = \text{Energy (kWh)} \times \text{Electricity Price per kWh}$
- $\text{Weighted Compute Utilisation} = 0.7 \cdot \text{GPU Util \%} + 0.3 \cdot \text{CPU Util \%}$

### Slide 8: Dashboard & Live Demonstration (2:30)
- Walk through the 8-page light-mode Streamlit + Plotly suite (`Overview`, `Workload Management`, `Scheduler Comparison`, `Scheduling Insights`, `Sustainability Analytics`, `Simulation Lab`, `Reports & History`, `About & Methodology`).
- Run the live simulation in `Simulation Lab` and inspect `Reports & History` exports.

### Slide 9: Experimental Results (1:15)
All results below are **actual measured synthetic outputs** (`SYNTHETIC_MODEL_DATA`, `seed=42`, `24×60m` slots, `500 kW`, `64` GPUs):

| Scenario | Scheduler | Completed / Total | Rejected | Energy (kWh) | Carbon (kg CO₂e) | Modelled Water (L) | Cost (units) | Avg Wait (slots) | Energy / Completed Job | Carbon / Completed Job |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **30 Jobs** | FCFS Baseline | 30 / 30 | 0 | 194.19 | 90.90 | 341.89 | 1238.11 | 0.00 | 6.47 kWh | 3.03 kg |
| **30 Jobs** | EcoSync AI | 30 / 30 | 0 | 194.19 | 90.29 | 341.56 | 1217.57 | 0.83 | 6.47 kWh | 3.01 kg |
| **100 Jobs** | FCFS Baseline | 82 / 100 | 18 | 612.55 | 299.09 | 1056.06 | 3924.82 | 0.74 | 7.47 kWh | 3.65 kg |
| **100 Jobs** | EcoSync AI | 89 / 100 | 11 | 563.95 | 275.68 | 976.60 | 3675.27 | 1.42 | 6.34 kWh | 3.10 kg |

*Note on differing completion counts:* In the 100-job run, completion counts differ (`82` vs `89`), so total energy/carbon alone can be misleading; reporting per-completed-job intensity alongside totals provides a clearer comparison.

### Slide 10: Limitations & Future Work (0:45)
- **Current Limitations:** Synthetic data (`SYNTHETIC_MODEL_DATA`), linear WUE water model, constant per-job power draw, constructive heuristic (not MILP).
- **Future Work (Post-Hackathon):** Real grid carbon/tariff API adapters, dynamic server idle/active power curves, MILP solver benchmarking, and hardware-in-the-loop telemetry.

---

## Pre-Presentation Screenshot Checklist
- [ ] `Overview Dashboard` (`seed=42`, 30 jobs)
- [ ] `Workload Management` (filtered view + job rationale panel)
- [ ] `Scheduler Comparison` (FCFS vs EcoSync cards + 13-metric table)
- [ ] `Scheduling Insights` (Gantt timeline with low-carbon shading)
- [ ] `Sustainability Analytics` (Energy/Carbon/Water charts)
- [ ] `Simulation Lab` (100-job run configuration & output)
- [ ] `Reports & History` (persisted runs + export buttons)
- [ ] `About & Methodology` (limitations & synthetic data disclaimer)
