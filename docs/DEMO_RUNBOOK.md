# EcoSync AI — Live Hackathon Demo Runbook (5–7 Minutes)

> **Pre-Demo Check:** Start the dashboard locally before stepping on stage:
> ```powershell
> C:\Users\NaanMudhalvan\AppData\Local\Python\pythoncore-3.14-64\python.exe -m streamlit run app.py
> ```
> Open `http://localhost:8501` in a `1440×900` browser window.

---

## Minute 0:00–1:00 — Problem & Empty-State Transparency
1. Show the initial **Overview Dashboard** empty state.
2. Point out the **`● Simulated Synthetic Data`** header badge: explain that EcoSync AI is a controlled simulation platform (`SYNTHETIC_MODEL_DATA`)—not connected to live data-centre hardware—designed to test how AI workload scheduling trades off electricity, modelled cooling water, carbon emissions, compute utilisation, and tariff cost.
3. Click **`▶ Run Default Synthetic Simulation`** (`seed=42`, `30` synthetic workloads, `24` hourly slots).

## Minute 1:00–2:00 — Overview & Workload Classification
1. On **Overview Dashboard**, highlight the 5 KPIs (`30/30` completed, `194.19 kWh`, `90.29 kg CO₂e`, `27.8%` avg GPU util) and the **Workload Execution Overview** bar chart (lime bars = lower-carbon windows).
2. Click **Workload Management** in the left sidebar:
   - Point out the **Urgent Workload Policy** (immediate dispatch, `8` jobs) vs **Flexible Workload Policy** (shiftable within `[arrival_slot, deadline_slot]`, `22` jobs).
   - Filter by `Flexible` and select a shifted job (e.g. `JOB-0001` or a deferred flexible job) to show the live **Scheduler Decision Rationale**.

## Minute 2:00–3:30 — Fair Comparison & Scheduling Insights
1. Click **Scheduler Comparison**:
   - Point out the **Fair Comparison Basis** banner (identical `30` workloads, `24×60m` horizon, `500 kW` power cap, `64` GPUs, `seed=42`).
   - Show actual `seed=42` numbers:
     - **FCFS Baseline:** `30/30` completed, `194.19 kWh`, `90.90 kg CO₂e`, `341.89 L` (modelled), `1238.11` cost, `0.00` slots avg wait.
     - **EcoSync AI:** `30/30` completed, `194.19 kWh`, `90.29 kg CO₂e`, `341.56 L` (modelled), `1217.57` cost, `0.83` slots avg wait.
   - Explicitly explain the trade-off: total energy is identical (`194.19 kWh`) because all 30 jobs fit in both runs; EcoSync trades `+0.83` slots of average flexible wait time for lower carbon, modelled water, and tariff cost.
2. Click **Scheduling Insights** and **Sustainability Analytics**:
   - Show the **Gantt Timeline** with green low-carbon slot shading and the **Energy / Carbon / Water** per-slot curves.

## Minute 3:30–5:30 — Live Simulation Lab (Controlled 100-Job Contention Scenario)
1. Click **Simulation Lab**.
2. Demonstrate **Reset** first if asked, or set **Workload Count = `100`** (keeping `seed=42` and `Comparison (FCFS vs EcoSync)`).
3. Click **`▶ Run Simulation`**:
   - Show that under higher load (`100` jobs), **FCFS** completes `82/100` (`18` rejected) while **EcoSync** completes `89/100` (`11` rejected) on this synthetic trace.
   - Note why total metrics alone can be misleading when completion counts differ, and reference normalised per-completed-job intensity (`FCFS: 7.47 kWh/job, 3.65 kgCO₂e/job` vs `EcoSync: 6.34 kWh/job, 3.10 kgCO₂e/job`).

## Minute 5:30–6:30 — Reports, Exports & Limitations
1. Click **Reports & History**: show the persisted run (`SIM-2026-...`) and click **`⬇ Export Run CSV`** / **`⬇ Export Run JSON`**.
2. Click **About & Methodology**: briefly close on our scientific transparency—synthetic data (`SYNTHETIC_MODEL_DATA`), linear WUE cooling-water assumption, constructive heuristic (not MILP), and zero real-world savings claims.
