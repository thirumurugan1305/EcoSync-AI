# EcoSync AI — Technical Defence & Judge Q&A Preparation

### 1. Why is EcoSync needed?
AI training and batch workloads are often scheduled strictly on arrival (FCFS), ignoring time-varying grid carbon intensity, cooling-water stress, and electricity tariffs. EcoSync AI provides a reproducible simulation testbed to quantify how shifting deferrable workloads within their deadlines trades off waiting time against environmental and cost metrics.

### 2. Why use FCFS as the baseline?
First-Come, First-Served (FCFS) is the standard, neutral non-aware dispatching baseline. In our implementation (`FCFSScheduler`), FCFS is never artificially handicapped—it dispatches jobs immediately at the earliest feasible slot respecting arrival time, hardware capacity, power cap, and deadlines.

### 3. How does EcoSync select a scheduling slot?
Urgent jobs are placed at their earliest feasible slot immediately. Flexible jobs are ordered by `(deadline_slot, slack_slots, arrival_slot, job_id)` and evaluated across all feasible candidate slots in `[arrival_slot, deadline_slot - duration_slots]`. Each candidate window is scored by a min-max normalised weighted sum (minimising carbon, water, power utilisation, cost, and a per-job waiting penalty `starvation_aging_weight * wait_ratio`, while rewarding weighted GPU/CPU utilisation).

### 4. How are deadlines enforced?
`check_window_feasibility()` enforces `start_slot + duration_slots <= deadline_slot` for both schedulers. If no feasible slot exists before `deadline_slot` (or `num_slots`) within GPU, CPU, memory, and power limits, the job is explicitly marked `REJECTED` with a recorded reason. Deadline enforcement prevents scheduling past a deadline, though it cannot guarantee completion when cluster capacity is exhausted.

### 5. How is carbon calculated?
For each simulated slot, `energy_kwh = used_power_kw * slot_duration_hours`, and `carbon_kg = energy_kwh * (grid_carbon_intensity_gco2_per_kwh / 1000.0)` using that exact slot's synthetic grid carbon intensity.

### 6. How is water estimated?
`water_liters = energy_kwh * cooling_water_factor_l_per_kwh`. This is explicitly a **modelled estimate** using a synthetic Water Usage Effectiveness (WUE) factor (`SYNTHETIC_MODEL_DATA`), not measured physical chiller or evaporative water consumption.

### 7. Why can EcoSync consume more of one resource in some scenarios?
Multi-objective optimisation involves genuine trade-offs. For example, in our M4.3 sensitivity analysis with `Stable Carbon (amp=0)`, EcoSync traded a `+0.36 L` increase in modelled cooling water (`342.25 L` vs `341.89 L`) to achieve lower electricity cost (`1221.17` vs `1238.11`) and slightly lower carbon (`101.15` vs `101.45 kg`). Similarly, EcoSync trades higher average wait time (`0.83` vs `0.00` slots in the 30-job baseline) for lower carbon and cost.

### 8. How do you ensure a fair comparison?
`compare_schedulers()` passes identical deep-copied `WorkloadJob` lists, identical `EnvironmentSeries`, identical `SimulationConfig` (horizon, slot duration, power cap, GPU/CPU/RAM capacity), and the identical `DefaultSustainabilityEvaluator` to both schedulers.

### 9. Why use synthetic data?
Using seeded synthetic data (`SYNTHETIC_MODEL_DATA`) guarantees 100% reproducibility, avoids unverified claims about proprietary Indian data-centre measurements or utility tariffs, and enables controlled sensitivity testing across extreme scenarios (e.g., zero carbon, zero price, 500-job contention).

### 10. What are the limitations?
1. Synthetic workloads and environmental curves (no live telemetry).
2. Linear WUE cooling-water model (no physical HVAC thermodynamics).
3. Constant per-job power draw across active slots (no DVFS or idle server base load).
4. Constructive multi-objective heuristic (not a global MILP solver).
5. `starvation_aging_weight` is a per-job deferral penalty during slot scoring, not an inter-job aging priority queue.

### 11. How would this work with a real data-centre API?
`BaseScheduler` and `EnvironmentSeries` are decoupled from the UI and generators. A real deployment would implement a live telemetry adapter producing `EnvironmentSeries` (from grid carbon APIs like Electricity Maps/WattTime and utility tariff feeds) and `WorkloadJob` streams (from Slurm/Kubernetes queues), without rewriting the simulation or scoring contracts.

### 12. What would be required before real deployment?
1. Replace synthetic generators with validated historical and real-time grid, weather, and cluster power telemetry.
2. Calibrate WUE and server power models against measured facility HVAC and PDU data.
3. Add fault tolerance, authentication, and non-blocking async queue integration with cluster orchestrators (e.g., Kubernetes/Slurm).
4. Benchmark against an exact solver (e.g., OR-Tools MILP) on real workload traces.
