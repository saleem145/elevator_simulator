# Elevator Simulator

A discrete-time, destination-dispatch elevator simulator in Python. It supports multiple elevators, configurable floor coverage, pluggable passenger-assignment schedulers, independent direction-selection heuristics, synthetic traffic generation, and comparisons of passenger waiting and travel times.

The implementation is designed for the [Elevator System Simulation take-home project](#assignment-alignment), with additional scheduling and experimentation features.

## Quick start

Run these commands from the repository root. Python 3 and `pandas` are required; install `matplotlib`, `pytest`, and `pytest-cov` for plotting and testing.

```bash
python -m pip install pandas numpy matplotlib jupyterlab ipykernel pytest pytest-cov

python -m scripts.generate_requests \
  --passengers 100 --floors 20 --duration 100 --seed 42 \
  --output data/requests.csv

python -m scripts.simulation \
  --input data/requests.csv --elevators 4 --floors 20 \
  --capacity 8 --scheduler round_robin_scheduler \
  --output data/elevator_positions.csv
```

The simulation writes one CSV containing all elevator positions at each time step and prints passenger summary statistics. The CLI creates *identical* elevators; zoned and express configurations can be created through the Python API.

## Project layout

```text
scripts/
  generate_requests.py        # Synthetic passenger requests
  simulation.py               # Command-line simulation
src/
  passenger.py                # Passenger lifecycle and durations
  passenger_collection.py     # Floor-indexed passenger queues
  elevator.py                 # Movement, boarding, dropoff
  system.py                   # Simulation clock and dispatch
  create_elevators.py         # Identical, zoned, express factories
  schedulers/                 # Assignment policies and cost functions
  direction_heuristics/       # Elevator movement direction policies
  utils/
    requests.py               # CSV request loading
    logger.py                 # Position CSV and summary statistics
    plots.py                  # Elevator activity plots
unit/                         # pytest unit tests
notebooks/                    # Eight simulation and comparison notebooks
```

## Input and time model

The request CSV has columns `time,id,source,dest`:

```csv
time,id,source,dest
0,passenger1,1,15
0,passenger2,1,7
10,passenger3,20,1
```

- Floors are numbered from `0` to `num_floors - 1`.
- A request includes its arrival time, passenger ID, source floor, and destination floor. Source and destination must differ.
- The simulation advances one discrete time unit at a time; one floor of travel takes one time unit.
- Requests are activated at their request times, not in advance. Passengers are assigned to a specific eligible elevator for their complete journey.
- Elevator capacity and travel direction are enforced by the elevator simulation; schedulers may use approximate costs that do not explicitly account for capacity.

### Generate reproducible requests

```bash
python -m scripts.generate_requests \
  --passengers 1000 --floors 20 --duration 500 --seed 42 \
  --output data/requests.csv
```

The generator supports `--passengers` (default `100`), `--floors` (default `20`), `--duration` (default `100`), `--seed` (optional), `--floor_probability` (optional), and `--output` (default `requests.csv`). The `time` values are generated in the interval from `0` through `duration - 1`.

For uniform initial floor draws with `F` floors:

$$
P(F_{\mathrm{draw}}=f)=\frac{1}{F},\qquad f\in\{0,\ldots,F-1\}.
$$

With `--floor_probability p`, the *unconditioned* floor-selection probabilities are:

$$
P(F_{\mathrm{draw}}=f)=
\begin{cases}
p, & f=0,\\[4pt]
\dfrac{1-p}{F-1}, & f\in\{1,\ldots,F-1\}.
\end{cases}
$$

For example, `--floor_probability 0.7` with 20 floors gives floor 0 a probability of `0.7` on each initial draw and each other floor `0.3/19`. Destination selection is conditioned on being different from the source, so the final destination distribution is **not** simply the unconditioned draw distribution. Values must satisfy `0 <= p < 1` (and the generator needs a feasible source/destination pair).

## Architecture

### Passenger lifecycle and measured durations

Each passenger starts waiting, boards an elevator, and is eventually dropped off. For a completed passenger `i`, define the request, pickup, and dropoff timestamps as `r_i`, `p_i`, and `d_i`:

$$
W_i=p_i-r_i,\qquad R_i=d_i-p_i,\qquad T_i=d_i-r_i=W_i+R_i.
$$

Here `W_i` is observed **wait time**, `R_i` is observed **travel time**, and `T_i` is observed **total time**. These are measured outcomes, not the scheduling cost estimates.

For `N` completed passengers, the observed mean and maximum waiting times are:

$$
\overline{W}=\frac{1}{N}\sum_{i=1}^{N}W_i,
\qquad
W_{\max}=\max_{1\le i\le N}W_i.
$$

### Responsibility boundaries

- **`System`** manages simulation time, request activation, eligibility, assignment, elevator updates, and result collection.
- **`Elevator`** maintains waiting and onboard queues, floor position, direction, capacity, and movement logic.
- **`BaseScheduler`** defines the passenger-to-elevator selection interface; `CostBasedScheduler` provides a shared minimum-cost selection algorithm.
- **Direction heuristics** determine how an assigned elevator moves; they are separate from which elevator is assigned.

Schedulers are **objects**, not strings, when passed to `System`:

```python
from src.schedulers import RoundRobinScheduler
from src.system import System

scheduler = RoundRobinScheduler()
system = System(elevators=elevators, scheduler=scheduler)
elevator_dfs, passenger_df = system.run(requests)
```

`System` calls `scheduler.set_system(self)` to attach the System. Stateful schedulers implement `reset()` to clear assignment history; stateless schedulers inherit the default no-op reset.

### Eligibility

`System.eligible_elevators(passenger)` returns elevators that can serve **both** source and destination without a transfer. All schedulers use this eligibility check. Elevator-to-elevator transfers are not currently supported.

## Scheduling algorithms

The CLI accepts the following names with `--scheduler`. Python code can obtain a scheduler class with `get_scheduler(name)` and then instantiate it with `()`.

| CLI scheduler name | Selection rule |
|---|---|
| `round_robin_scheduler` | Next eligible elevator in circular order |
| `least_recently_assigned_scheduler` | Eligible elevator assigned least recently |
| `estimated_wait_time_scheduler` | Lowest estimated pickup wait for the incoming passenger |
| `estimated_travel_time_scheduler` | Lowest estimated travel time after pickup |
| `estimated_total_time_scheduler` | Lowest estimated pickup wait plus travel time |
| `estimated_max_wait_time_scheduler` | Lowest maximum **elapsed** wait among existing waiting passengers |
| `estimated_total_wait_time_scheduler` | Lowest sum of **elapsed** waits among existing waiting passengers |
| `onboard_passenger_count_scheduler` | Fewest passengers currently onboard |
| `waiting_passenger_count_scheduler` | Fewest passengers currently waiting for pickup |

For a cost-based scheduler and incoming passenger `p`, the shared selection method chooses:

$$
e^*=\operatorname*{arg\,min}_{e\in\mathcal{E}(p)} C(e,p),
$$

where `E(p)` is the ordered list of eligible elevators. Ties select the first elevator in that list.

### Estimated pickup wait

The wait-time scheduler uses the elevator's current floor, direction, passenger's pickup floor and requested direction, and an approximate endpoint of the elevator's current sweep. An idle elevator has cost equal to the absolute distance to the pickup floor. An elevator moving toward a same-direction pickup may serve it directly; otherwise the estimator approximates completing the current sweep and returning. It does **not** simulate every future stop or capacity constraint.

### Estimated travel time

For passenger source `s` and destination `d`:

$$
\widehat{R}(e,p)=|d-s|+N_{\mathrm{stops}}(e,p).
$$

`N_stops` counts **distinct** estimated intermediate stop floors strictly between source and destination. It includes relevant onboard destinations and pickup/destination floors of waiting passengers travelling in the passenger's direction. Each distinct intermediate stop adds one simulated time unit. Pickup waiting time is excluded.

The estimated-total-time scheduler combines the two estimators:

$$
\widehat{T}(e,p)=\widehat{W}(e,p)+\widehat{R}(e,p).
$$

### Existing-passenger waiting costs

Let `Q_e` be the set of passengers already waiting for elevator `e`, and let `t` be `System.current_time`. For each `j` in `Q_e`, elapsed wait is `t-r_j`.

Maximum elapsed waiting-time cost:

$$
C_{\mathrm{max\,wait}}(e,p)=
\begin{cases}
\max\limits_{j\in Q_e}(t-r_j), & Q_e\ne\varnothing,\\[4pt]
0, & Q_e=\varnothing.
\end{cases}
$$

Total elapsed waiting-time cost:

$$
C_{\mathrm{total\,wait}}(e,p)=\sum_{j\in Q_e}(t-r_j).
$$

Both costs exclude the incoming passenger until assigned and exclude passengers who have boarded. Despite the `Estimated` prefix in their class names, these are calculations from **elapsed waits**, not forecasts of final waits. The two count-based costs are `elevator.travelling_passenger_count()` and `elevator.waiting_passenger_count()` respectively.

## Weighted cost-based scheduling

`WeightedCostBasedScheduler` combines instantiated cost-based scheduler objects with nonnegative, finite weights. Weights need not sum to one.

For `K` component schedulers:

$$
C_{\mathrm{weighted}}(e,p)=\sum_{k=1}^{K}w_k\,C_k(e,p),
\qquad w_k\ge 0.
$$

A component with weight zero is skipped. Component costs can have very different scales, so equal numeric weights do not necessarily imply equal influence on elevator assignment.

```python
from src.schedulers import (
    EstimatedWaitTimeScheduler,
    EstimatedMaxWaitTimeScheduler,
    WeightedCostBasedScheduler,
)
from src.system import System

components = [
    EstimatedWaitTimeScheduler(),
    EstimatedMaxWaitTimeScheduler(),
]
scheduler = WeightedCostBasedScheduler(
    schedulers=components,
    weights=[1.0, 0.5],
)
system = System(elevators=elevators, scheduler=scheduler)
elevator_dfs, passenger_df = system.run(requests)
```

Update weights with `scheduler.set_weights([1.0, 2.0])`. The weighted scheduler propagates System attachment and reset calls to its components. The standard CLI accepts a single registered scheduler name; configure weighted combinations through the Python API.

## Experiment: mean versus maximum wait

You can compare different scheduler weights using the *same* request set and initial elevator configuration. Run each experiment from a reset state. `System.run()` is a one-run operation; use `system.reset(requests)` before another run, as appropriate for your workflow.

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Assumes `system`, `scheduler`, and `requests` were created above.
results = []
for weight in np.linspace(0, 10, 51):
    scheduler.set_weights([1.0, float(weight)])
    system.reset(requests)
    _, passenger_df = system.run(requests)
    waits = passenger_df['wait_time'].dropna()
    results.append({
        'weight': float(weight),
        'mean_wait': float(waits.mean()),
        'max_wait': float(waits.max()),
    })

results_df = pd.DataFrame(results)
results_df.to_csv('data/weight_sweep.csv', index=False)

scatter = plt.scatter(
    results_df['mean_wait'], results_df['max_wait'],
    c=results_df['weight'], cmap='viridis'
)
plt.xlabel('Mean waiting time (steps)')
plt.ylabel('Maximum waiting time (steps)')
plt.colorbar(scatter, label='Maximum-wait component weight')
plt.grid(alpha=0.3)
plt.show()
```

This is a parameter sweep, not a guarantee of finding a global optimum. A configuration is Pareto-dominated when another has no higher mean or maximum wait and is strictly better in at least one of them. A weighted objective for *selecting among observed outcomes* can be defined separately from the scheduler's own cost:

$$
J_{\lambda}=\lambda\frac{\overline{W}}{W_{\mathrm{mean,ref}}}
+(1-\lambda)\frac{W_{\max}}{W_{\mathrm{max,ref}}},
\qquad 0\le\lambda\le1,
$$

where both reference values must be positive and held fixed across experiments. The parameter `lambda` expresses the relative importance of the two **measured** outcomes; it is distinct from the component scheduler weights.

## Direction heuristics and elevator configurations

Available direction heuristics are `nearest_request_heuristic` and `longest_waiting_passenger_heuristic`. Specify one using `--heuristic` on the simulation CLI. The former chooses movement based on nearby outstanding requests; the latter prioritizes the longest-waiting request according to its implementation.

`src/create_elevators.py` contains `create_identical_elevators()`, `create_zoned_elevators()`, and `create_express_elevators()` factories. Identical elevators can serve all building floors; zoned/express factories restrict service floors. For custom configurations, construct the elevators programmatically and pass the list to `System`.

## Output and analysis

The CLI output file contains one row per time step and a column for each elevator:

```csv
time,elevator_0,elevator_1,elevator_2
0,0,10,19
1,1,10,18
2,2,9,17
```

`System.run()` returns `(elevator_dfs, passenger_df)`. The passenger DataFrame contains request/assignment information, pickup and dropoff timestamps, and `wait_time`, `travel_time`, and `total_time`. The CLI prints total/completed passenger counts and min/max/average durations for completed trips. It does not write a passenger CSV by default.

For elevator trajectory and activity plots:

```python
from src.utils.plots import plot_elevators
plot_elevators(elevator_dfs)
```

The plotting utility supports one or two simulation results, showing elevator floor, onboard count, and net boarding-minus-dropoff activity over time.

## Jupyter notebooks

The [`notebooks/`](notebooks/) directory contains eight runnable exploration notebooks. They demonstrate the Python API, visualize elevator trajectories and passenger outcomes, and compare scheduling policies and elevator configurations.

| Notebook | Purpose |
| --- | --- |
| [`elevator_simulator.ipynb`](notebooks/elevator_simulator.ipynb) | Basic simulation with identical elevators and round-robin assignment; plots elevator and passenger behavior. |
| [`scheduler_comparison.ipynb`](notebooks/scheduler_comparison.ipynb) | Compare round-robin assignment with estimated-wait-time assignment on the same request set. |
| [`heuristic_comparison.ipynb`](notebooks/heuristic_comparison.ipynb) | Compare `nearest_request_heuristic` and `longest_waiting_passenger_heuristic` using single-elevator simulations. |
| [`zoning.ipynb`](notebooks/zoning.ipynb) | Run a zoned-elevator configuration with restricted floor coverage. |
| [`zoning_comparison.ipynb`](notebooks/zoning_comparison.ipynb) | Compare identical and zoned elevator configurations. |
| [`express.ipynb`](notebooks/express.ipynb) | Simulate express elevators with specified stop sets and initial floors. |
| [`express_comparison.ipynb`](notebooks/express_comparison.ipynb) | Compare identical and express elevator configurations. |
| [`min_max_wait_time_tradeoff.ipynb`](notebooks/min_max_wait_time_tradeoff.ipynb) | Sweep weighted scheduler costs and examine observed mean, standard deviation, and maximum passenger waiting times. |

### Running the notebooks

From the **repository root**, install the dependencies and launch JupyterLab:

```bash
python -m pip install pandas numpy matplotlib jupyterlab ipykernel
python -m jupyter lab
```

Open a notebook from `notebooks/`, choose the Python kernel, and run its cells in order. Run Jupyter from the repository root so imports such as `from src.system import System` can resolve. In VS Code Codespaces, you can also open an `.ipynb` directly and select the Python environment as the kernel.

The repository includes `data/requests.csv` and `data/requests_50.csv`. The notebooks currently reference **absolute Codespaces paths** such as `/workspaces/elevator_simulator/data/requests.csv`; change those paths if your checkout is located elsewhere. A portable alternative, when the notebook's working directory is the repository root, is:

```python
from pathlib import Path
from src.utils.requests import load_requests

requests = load_requests(str(Path("data/requests.csv")))
```

The comparison notebooks using `requests_50.csv` should use `Path("data/requests_50.csv")` instead. Check the current notebook working directory with `Path.cwd()` before replacing paths; relative paths are resolved from that directory, not necessarily from the notebook file's location.

### Mean–maximum waiting-time experiment

[`min_max_wait_time_tradeoff.ipynb`](notebooks/min_max_wait_time_tradeoff.ipynb) constructs a `WeightedCostBasedScheduler` with `EstimatedWaitTimeScheduler` and `EstimatedMaxWaitTimeScheduler`. It evaluates weights of the form `[1.0, weight]` over 50 values from `0` to `1` and records `(weight, mean, std, max)` from the resulting passenger waiting times. These are **observed simulation outcomes**; they are distinct from the component schedulers' estimated costs.

For a valid comparison, each simulation must start with equivalent elevator and passenger state. See [Experiment: mean versus maximum wait](#experiment-mean-versus-maximum-wait) for a reusable sweep example and scatter plot of mean versus maximum wait.

## Testing and coverage

```bash
# All unit tests
python -m pytest unit/ -v

# Terminal missing-lines report and HTML report
python -m pytest unit/ -v \
  --cov=src --cov-branch \
  --cov-report=term-missing --cov-report=html

# Enforce an overall 100% coverage threshold
python -m pytest unit/ -v \
  --cov=src --cov-branch --cov-report=term-missing \
  --cov-report=html --cov-fail-under=100
```

Open `htmlcov/index.html` to inspect uncovered lines and branches. A 100% coverage percentage does not prove that every behavior is correct.

## Assumptions, limitations, and future work

- The model uses discrete time and one time unit per floor, rather than real elevator acceleration, door dwell time, or passenger boarding delays.
- Assignment is destination-aware: a passenger provides both endpoints in advance and is assigned to one elevator.
- No inter-elevator transfers are supported.
- The estimated pickup/travel cost functions are heuristics, not exact route forecasts; they do not fully model capacity or future arrivals.
- A scheduler chooses the elevator; a direction heuristic controls its movement.
- The CLI currently constructs identical elevators; heterogeneous configurations use the Python API.
- Further work could add transfer-aware routing, capacity-aware predicted costs, richer traffic models, systematic parameter search, and broader fairness metrics.

## Assignment alignment

The supplied take-home specification requests eventual service, low passenger total time, capacity/direction constraints, a discrete-time destination-dispatch model, elevator position logs, and passenger summary statistics. The repository implements these core mechanisms and extends the assignment with alternative schedulers, express/zoned configurations, and experimentation utilities.

**Project time spent:** _Fill in actual hours before submission._

**Trade-offs and further improvements:** The assumptions and limitations above summarize implementation trade-offs and potential extensions. Replace or supplement them with your own decisions and priorities before submitting.

## Repository

[github.com/saleem145/elevator_simulator](https://github.com/saleem145/elevator_simulator)
