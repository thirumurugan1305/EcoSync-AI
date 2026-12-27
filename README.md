# EcoSync AI — Sustainable AI Workload Scheduling Simulator

**EcoSync AI** is a simulation-based intelligent multi-objective workload scheduler for sustainable AI data centres, built for **HACKFORGE '27**.

> **Project Status:** **M1 (Foundation & Simulation Engine)**, **M2 (Scheduling & Optimisation Engine)**, **M3 (Sustainability Analytics & Dashboard)**, and **M4 (Testing, Validation & Hackathon Readiness)** are complete.

## Hackathon & Presentation Deliverables
- [Live Demo Runbook (5–7 min)](docs/DEMO_RUNBOOK.md)
- [Presentation Outline & Speaker Notes (12 min + 8 min Q&A)](docs/PRESENTATION_OUTLINE.md)
- [Judge Technical Q&A](docs/JUDGE_QA.md)
- [Handover, Git Plan & Validation Summary](docs/HANDOVER_AND_VALIDATION.md)

---

## Project Architecture

```text
EcoSync AI/
├── config/
│   └── default_config.yaml      # Externalized simulation, workload, environment & scheduler settings
├── ecosync/
│   ├── config/                  # Pydantic configuration schemas & YAML loader
│   ├── workloads/               # Workload models, urgent/flexible classifier, synthetic generator
│   ├── environment/             # Synthetic time-slot environmental models, generator & CSV loader
│   ├── simulation/              # Time-slot SimulationEngine, capacity checks & fair comparison
│   ├── scheduling/              # BaseScheduler, FCFSScheduler & EcoSyncScheduler
│   ├── sustainability/          # 5-dimension sustainability & operational calculator
│   └── dashboard/               # Light-mode Streamlit + Plotly 8-page dashboard & local history
├── tests/                       # Pytest unit & integration test suite
├── app.py                       # Streamlit dashboard launcher (M3)
├── main.py                      # CLI comparison entry point (M1/M2)
├── pyproject.toml
└── requirements.txt
```

## Scheduling Behaviour & Assumptions

- **FCFS Baseline:** Processes jobs strictly in arrival order at the earliest feasible slot respecting GPU, CPU, memory, power, and deadline constraints.
- **EcoSync Multi-Objective Heuristic:** Minimises a normalised 5-dimension score (`carbon`, `water`, `power`, `cost`, minus `compute efficiency`). Urgent jobs are placed immediately; flexible jobs are ordered by `(deadline_slot, slack_slots, arrival_slot, job_id)` and shifted within their feasible slack window.
- **Per-Job Waiting Penalty (`starvation_aging_weight`):** Kept for configuration compatibility; applies a per-job waiting/deferral penalty (`starvation_aging_weight * wait_ratio`) during candidate-slot scoring to discourage unnecessary future-slot deferral. It does **not** implement inter-job aging-based dispatch priority.
- **Deadline Enforcement:** Prevents scheduling a job beyond its `deadline_slot`, but does not guarantee completion when feasible cluster resources are unavailable.

## Synthetic Data Notice

All workload batches and environmental time series are **explicitly synthetic** (`is_synthetic=True`, `data_source_label="SYNTHETIC_MODEL_DATA"`). They are designed for reproducible simulation and algorithmic benchmarking and **do not** represent actual measurements from Indian data centres, utility tariffs, water usage, or grid carbon intensity.

## Running Locally on Windows

### 1. Install dependencies
```powershell
python -m pip install -r requirements.txt
```
*(If `python` is not on your `PATH`, use the full path to your Python 3.11+ executable, e.g. `C:\Users\<User>\AppData\Local\Python\pythoncore-3.14-64\python.exe`.)*

### 2. Run the CLI comparison demo
```powershell
python main.py
```

### 3. Launch the Streamlit dashboard
```powershell
python -m streamlit run app.py
```

### 4. Run the unit & integration test suite
```powershell
python -m pytest
```
