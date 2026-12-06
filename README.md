# Elevator Simulator

A Python-based, discrete-time elevator simulation framework for experimenting with elevator scheduling algorithms, direction-selection heuristics, and different elevator configurations.

The simulator supports synthetic passenger request generation, configurable elevator scheduling, passenger lifecycle tracking, and analysis of waiting and travel times.

The project separates elevator behavior, passenger assignment, simulation execution, and reporting into independent components, making it possible to experiment with different algorithms without modifying the underlying simulation engine.

## Features

- Discrete-time simulation of multiple elevators.
- Configurable elevator capacity and initial positions.
- Synthetic passenger request generation with reproducible random seeds.
- Optional weighted traffic generation to simulate increased lobby traffic.
- Five elevator scheduling algorithms.
- Two direction-selection heuristics.
- Support for identical, zoned, and express elevator configurations.
- Eligibility-aware scheduling based on elevator service floors.
- Passenger waiting-time, travel-time, and total-time statistics.
- Single CSV output containing the positions of all elevators at each simulation time step.
- Unit testing using pytest, including code coverage reporting.

## Project Structure

The main project components are organized as follows:

```text
elevator_simulator/
├── README.md
├── data/
├── notebooks/
├── scripts/
│   ├── generate_requests.py
│   └── simulation.py
├── src/
│   ├── __init__.py
│   ├── passenger.py
│   ├── passenger_collection.py
│   ├── elevator.py
│   ├── system.py
│   ├── create_elevators.py
│   ├── schedulers/
│   │   ├── __init__.py
│   │   ├── base_scheduler.py
│   │   ├── round_robin_scheduler.py
│   │   ├── least_recently_assigned_scheduler.py
│   │   ├── estimated_wait_time_scheduler.py
│   │   ├── estimated_travel_time_scheduler.py
│   │   └── estimated_total_time_scheduler.py
│   ├── direction_heuristics/
│   │   ├── __init__.py
│   │   ├── base_direction_heuristic.py
│   │   ├── nearest_request_heuristic.py
│   │   └── longest_waiting_passenger_heuristic.py
│   └── utils/
│       ├── requests.py
│       └── logger.py
└── unit/
```

The structure above reflects the source files discussed during development. The exact contents of the GitHub directories, particularly `notebooks/`, have not been fully verified.

## Getting Started

### Requirements

- Python 3
- pandas
- pytest (for unit testing)
- pytest-cov (for coverage reporting)

Install the required packages:

```bash
python -m pip install pandas pytest pytest-cov
```

Clone the repository:

```bash
git clone https://github.com/saleem145/elevator_simulator.git
cd elevator_simulator
```

Run all Python commands from the repository's root directory.

### Quick Start

The simulation workflow consists of two steps:

1. Generate synthetic passenger requests.
2. Run the elevator simulation using those requests.

**Step 1: Generate passenger requests**

```bash
python -m scripts.generate_requests --passengers 100 --floors 20 --duration 100 --seed 42 --output data/requests.csv
```

**Step 2: Run the simulator**

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --output data/elevator_positions.csv
```

The simulator writes elevator positions to `data/elevator_positions.csv` and prints passenger summary statistics to the terminal.

---

## 1. Generating Synthetic Passenger Requests

The `scripts/generate_requests.py` script generates random passenger requests.

Each passenger request specifies:

- The time at which the passenger requests service.
- A unique passenger identifier.
- The source floor.
- The destination floor.

The generator ensures that the source and destination floors are different.

### Example

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --output data/requests.csv
```

This generates 1,000 passenger requests for a 20-floor building.

Request arrival times are uniformly distributed between simulation steps 0 and 499.

### Command-Line Arguments

| Argument | Description | Default |
|---|---|---|
| `--passengers` | Number of passenger requests | 100 |
| `--floors` | Number of floors | 20 |
| `--duration` | Number of time steps during which requests arrive | 100 |
| `--seed` | Optional random seed | None |
| `--floor_probability` | Probability assigned to floor 0 during weighted selection | None |
| `--output` | Output CSV filename | `requests.csv` |

### Input Data Format

The generated CSV contains four columns:

| Column | Description |
|---|---|
| `time` | Passenger request time |
| `id` | Unique passenger identifier |
| `source` | Pickup floor |
| `dest` | Destination floor |

Illustrative example:

```csv
time,id,source,dest
0,passenger12,3,15
1,passenger7,0,12
2,passenger25,18,4
```

Requests are sorted by arrival time. Passengers with the same request time retain their original generation order.

### Uniform Floor Distribution

By default, all floors are selected uniformly.

For a building with \(F\) floors, each source floor has probability:

\[
P(\text{source}=f)=\frac{1}{F}
\]

The destination is selected uniformly from the remaining \(F-1\) floors.

Example:

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --output data/requests_uniform.csv
```

### Weighted Floor Distribution

The optional `--floor_probability` argument allows floor 0 to have a different selection probability.

This is useful for simulating buildings where a significant fraction of traffic originates from the lobby.

Example:

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --floor_probability 0.7 --output data/requests_weighted.csv
```

In this example, each initial floor-selection draw uses:

\[
P(0)=0.7
\]

For every other floor:

\[
P(f)=\frac{0.3}{19},\quad f=1,\ldots,19
\]

The destination is sampled from the same distribution, conditioned on being different from the source.

Consequently, the final destination distribution is not identical to the unconditional floor-selection distribution.

Valid probability values satisfy:

```text
0 <= floor_probability < 1
```

A probability of 1 is rejected. With two floors, a probability of 0 is also rejected when generating one or more passengers, because no valid source/destination pair would be possible.

### Reproducibility

The generator uses a dedicated random-number generator.

Providing the same seed and configuration produces the same passenger requests.

When `floor_probability` is omitted, the generator preserves the original uniform-sampling algorithm and its random-number sequence.

This allows scheduling algorithms to be compared using identical passenger request data.

---

## 2. Running the Elevator Simulation

The `scripts/simulation.py` script loads passenger requests, creates elevators, initializes the system, runs the simulation, and reports the results.

### Example

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler round_robin_scheduler --heuristic nearest_request_heuristic --output data/elevator_positions.csv
```

This configuration uses:

- Four elevators.
- Twenty floors.
- Eight-passenger capacity per elevator.
- Round-robin scheduling.
- Nearest-request direction selection.

### Command-Line Arguments

| Argument | Description | Default |
|---|---|---|
| `--input` | Passenger request CSV filename | Required |
| `--elevators` | Number of elevators | 3 |
| `--floors` | Number of floors | 52 |
| `--capacity` | Passenger capacity per elevator | 4 |
| `--scheduler` | Elevator assignment algorithm | `round_robin_scheduler` |
| `--heuristic` | Elevator direction-selection algorithm | `nearest_request_heuristic` |
| `--output` | Elevator positions CSV filename | `data/elevator_positions.csv` |

The command-line interface currently constructs identical elevators. Zoned and express configurations can be created programmatically.

---

## 3. Simulation Architecture

The simulation is organized around several core classes.

### Passenger

`Passenger` represents an individual elevator request.

A passenger contains:

- Passenger ID.
- Source floor.
- Destination floor.
- Request time.
- Pickup time.
- Dropoff time.
- Travel direction.

The passenger lifecycle allows the simulator to calculate:


Waiting time:

$$
T_{\text{wait}} = T_{\text{pickup}} - T_{\text{request}}
$$

Travel time:

$$
T_{\text{travel}} = T_{\text{dropoff}} - T_{\text{pickup}}
$$

Total time:

$$
T_{\text{total}} = T_{\text{dropoff}} - T_{\text{request}}
$$

Therefore:

$$
T_{\text{total}} = T_{\text{wait}} + T_{\text{travel}}
$$


### PassengerCollection

`PassengerCollection` manages groups of passengers indexed by floor.

The elevator uses separate collections for passengers waiting to travel upward, passengers waiting to travel downward, and onboard passengers travelling in each direction.

The collections support operations such as adding passengers, retrieving passengers at a floor, counting passengers, and locating outstanding requests.

### Elevator

`Elevator` models an individual elevator.

Each elevator maintains:

- A unique ID.
- Passenger capacity.
- Current floor.
- Direction of travel.
- Set of served floors.
- Waiting passengers.
- Onboard passengers.
- A direction-selection heuristic.

Elevators can have different served-floor configurations, allowing the same simulation engine to model conventional, zoned, and express elevator systems.

The elevator's update logic is responsible for movement, boarding, dropoffs, and direction changes.

### System

`System` coordinates the simulation.

It receives a collection of instantiated elevators and a scheduler name:

```python
system = System(
    elevators=elevators,
    scheduler="round_robin_scheduler"
)
```

The system is responsible for:

- Managing the elevator collection.
- Maintaining simulation time.
- Receiving passenger requests.
- Assigning requests using the selected scheduler.
- Updating elevators.
- Recording elevator and passenger activity.
- Returning simulation results as pandas DataFrames.

The simulation is executed using:

```python
elevator_dfs, passenger_df = system.run(requests)
```

### Elevator Eligibility

The system provides an `eligible_elevators(passenger)` method.

An elevator is eligible when it can serve both the passenger's source and destination floors without requiring a transfer.

This allows scheduling algorithms to work with heterogeneous elevator configurations.

---

## 4. Elevator Scheduling Algorithms

The scheduler determines which eligible elevator receives each incoming passenger request.

All scheduling algorithms inherit from `BaseScheduler` and implement:

```python
select_elevator(passenger)
```

The scheduler selects an elevator but does not register the passenger. Passenger registration is handled by `System`.

Five scheduling algorithms are available.

### 4.1 Round Robin

`round_robin_scheduler`

Assigns passengers to the next eligible elevator in circular order.

The scheduler maintains an index identifying the next elevator to consider.

Ineligible elevators are skipped.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler round_robin_scheduler --output data/round_robin.csv
```

### 4.2 Least Recently Assigned

`least_recently_assigned_scheduler`

Assigns each passenger to the eligible elevator that received a passenger assignment least recently.

The scheduler maintains a monotonically increasing assignment counter and records the most recent assignment sequence for each elevator.

Elevators that have never received an assignment are prioritized.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler least_recently_assigned_scheduler --output data/least_recently_assigned.csv
```

### 4.3 Estimated Wait Time

`estimated_wait_time_scheduler`

Selects the eligible elevator with the shortest estimated time to reach the passenger's pickup floor.

The estimate considers:

- Current elevator floor.
- Current direction.
- Passenger pickup floor.
- Passenger travel direction.
- Outstanding pickup and destination floors.
- Estimated reversal point.

The estimator assumes one simulation step per floor and uses an approximate model of the elevator's current directional sweep.

It does not fully simulate intermediate stops or capacity constraints.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_wait_time_scheduler --output data/estimated_wait_time.csv
```

### 4.4 Estimated Travel Time

`estimated_travel_time_scheduler`

Selects the eligible elevator with the shortest estimated travel time after pickup.

Unlike the estimated-wait-time scheduler, this algorithm does not consider the time required to reach the passenger.

The estimated travel time is:

$$
T_{\text{travel}} = |D-S| + N_{\text{stops}}
$$

Where:

- \(S\) is the source floor.
- \(D\) is the destination floor.
- \(N_{\text{stops}}\) is the estimated number of distinct intermediate stops.

Intermediate stops are estimated using onboard destinations and waiting passenger pickups and destinations in the requested travel direction.

Multiple passengers requiring the same stopping floor contribute only one stop.

The estimate does not explicitly model capacity or predict the elevator's exact state at pickup.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_travel_time_scheduler --output data/estimated_travel_time.csv
```

### 4.5 Estimated Total Time

`estimated_total_time_scheduler`

Selects the eligible elevator with the shortest estimated total passenger journey time.

The objective is:

\[
T_{\text{total}}=T_{\text{wait}}+T_{\text{travel}}
\]

The implementation reuses:

- `estimate_wait_time()` from `EstimatedWaitTimeScheduler`.
- `estimate_travel_time()` from `EstimatedTravelTimeScheduler`.

The class uses multiple inheritance to combine the two estimation methods.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_total_time_scheduler --output data/estimated_total_time.csv
```

---

## 5. Direction-Selection Heuristics

Each elevator has a direction-selection heuristic that determines its next direction of movement.

The direction-selection logic is separate from the scheduling algorithm.

### Nearest Request

`nearest_request_heuristic`

Prioritizes requests at the current floor and continuation in the current direction when appropriate.

Otherwise, it selects a direction toward a nearby waiting request.

### Longest Waiting Passenger

`longest_waiting_passenger_heuristic`

Prioritizes requests at the current floor and continuation in the current direction when appropriate.

Otherwise, it selects a direction toward the passenger with the earliest request time.

### Example

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --heuristic longest_waiting_passenger_heuristic --scheduler estimated_total_time_scheduler --output data/results.csv
```

Schedulers and direction heuristics can be combined independently.

---

## 6. Elevator Configurations

Elevators are constructed separately from `System`.

This design allows heterogeneous elevator configurations.

### 6.1 Identical Elevators

`create_identical_elevators()` creates elevators with the same capacity, served floors, and direction-selection heuristic.

```python
from src.create_elevators import create_identical_elevators

elevators = create_identical_elevators(
    num_elevators=4,
    num_floors=20,
    capacity=8,
    heuristic="nearest_request_heuristic"
)
```

All elevators serve floors 0–19.

Their initial positions are distributed approximately evenly:

```text
Elevator 0: Floor 0
Elevator 1: Floor 6
Elevator 2: Floor 12
Elevator 3: Floor 19
```

### 6.2 Zoned Elevators

`create_zoned_elevators()` creates elevators serving contiguous ranges of floors.

Each zone is specified by a tuple:

```python
(start_floor, end_floor)
```

Initial positions are provided separately.

```python
from src.create_elevators import create_zoned_elevators

elevators = create_zoned_elevators(
    zones=[
        (0, 9),
        (10, 19),
        (0, 19)
    ],
    initial_floors=[4, 14, 10],
    capacity=4,
    heuristic="nearest_request_heuristic"
)
```

This creates:

| Elevator | Served floors | Initial floor |
|---|---|---|
| 0 | 0–9 | 4 |
| 1 | 10–19 | 14 |
| 2 | 0–19 | 10 |

Zones may overlap.

### 6.3 Express Elevators

`create_express_elevators()` supports arbitrary, noncontiguous stopping floors.

Each elevator's stopping floors are specified using a set.

Python's set unpacking syntax provides a compact way to combine individual floors with ranges.

For example:

```python
{0, *range(10, 20)}
```

Represents floors 0 and 10–19.

A complete express elevator configuration:

```python
from src.create_elevators import create_express_elevators

elevators = create_express_elevators(
    stops=[
        set(range(0, 10)),
        {0, *range(10, 20)},
        set(range(0, 20))
    ],
    initial_floors=[4, 14, 10],
    capacity=4,
    heuristic="nearest_request_heuristic"
)
```

This creates:

| Elevator | Served floors | Initial floor |
|---|---|---|
| 0 | 0–9 | 4 |
| 1 | 0, 10–19 | 14 |
| 2 | 0–19 | 10 |

The second elevator provides express service between the lobby and floors 10–19.

### Running Custom Configurations

Custom configurations can be passed directly to `System`:

```python
from src.system import System

system = System(
    elevators=elevators,
    scheduler="estimated_total_time_scheduler"
)

elevator_dfs, passenger_df = system.run(requests)
```

The standard simulation CLI currently constructs identical elevators. To use zoned or express elevators, construct them in Python and pass them to `System`.

---

## 7. Simulation Output

The simulator writes one CSV file containing the positions of all elevators.

The output filename is specified using `--output`.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --output data/elevator_positions.csv
```

### Elevator Positions Log

The output contains:

- One row per recorded simulation time step.
- One column containing simulation time.
- One column per elevator containing its current floor.

Illustrative output:

```csv
time,elevator_0,elevator_1,elevator_2,elevator_3
0,0,6,12,19
1,1,6,11,19
2,2,7,10,18
3,3,8,9,17
```

The logger combines the elevator histories into a single DataFrame and verifies that their timestamps match.

It creates missing parent directories automatically.

### Passenger Summary Statistics

Passenger statistics are printed to standard output.

The statistics include:

- Total passengers.
- Completed passengers.
- Minimum, maximum, and average waiting time.
- Minimum, maximum, and average travel time.
- Minimum, maximum, and average total time.

Only completed passenger trips contribute to the timing statistics.

The simulator retains detailed passenger information internally in `passenger_df`, but the standard logger does not write a separate passenger CSV.

---

## 8. Comparing Scheduling Algorithms

The simulator is designed to support experiments with different scheduling strategies.

For a fair comparison, generate the passenger requests once and reuse the same input file.

### Generate a Common Dataset

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --output data/requests.csv
```

### Run Round Robin

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler round_robin_scheduler --output data/round_robin.csv
```

### Run Estimated Wait Time

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_wait_time_scheduler --output data/estimated_wait_time.csv
```

### Run Estimated Travel Time

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_travel_time_scheduler --output data/estimated_travel_time.csv
```

### Run Estimated Total Time

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_total_time_scheduler --output data/estimated_total_time.csv
```

The simulation prints passenger statistics for each run.

For automated comparisons, the returned `passenger_df` can be used to calculate and visualize performance metrics.

### Evaluation Metrics

Useful comparison metrics include:

| Metric | Description |
|---|---|
| Average waiting time | Mean time from request to pickup |
| Maximum waiting time | Worst observed passenger wait |
| Average travel time | Mean time from pickup to dropoff |
| Average total time | Mean time from request to dropoff |
| Completed passengers | Number of completed journeys |

Average statistics alone may conceal unusually long waits. Maximum values and distributions are also useful when comparing scheduling algorithms.

---

## 9. Jupyter Notebooks and Analysis

The repository includes a `notebooks/` directory for interactive analysis.

Jupyter notebooks can be used to examine simulation output, compare scheduling strategies, and visualize elevator and passenger performance.

The individual notebook filenames and their current contents have not yet been verified, so this section describes how to run notebooks rather than claiming specific analyses are already implemented.

### Install Jupyter

```bash
python -m pip install jupyterlab matplotlib
```

### Start JupyterLab

From the repository root:

```bash
python -m jupyter lab
```

Open the desired notebook from the `notebooks/` directory.

### Working with Simulation Results

The elevator positions log can be loaded using pandas:

```python
import pandas as pd

positions_df = pd.read_csv(
    "data/elevator_positions.csv"
)

print(positions_df.head())
```

A simple plot of elevator positions over time:

```python
import matplotlib.pyplot as plt

for column in positions_df.columns:
    if column != "time":
        plt.plot(
            positions_df["time"],
            positions_df[column],
            label=column
        )

plt.xlabel("Simulation Time")
plt.ylabel("Elevator Floor")
plt.title("Elevator Positions Over Time")
plt.legend()
plt.grid(True)
plt.show()
```

Additional analyses can use `passenger_df` returned by `System.run()` to study waiting times, travel times, and journey durations.

---

## 10. Unit Testing

The project uses pytest for unit testing.

Tests cover the simulator's core components, including passenger management, elevator construction, scheduling algorithms, direction heuristics, and logging.

### Run All Unit Tests

```bash
python -m pytest unit/ -v
```

### Run Tests with Coverage

```bash
python -m pytest unit/ -v --cov=src --cov-branch --cov-report=term-missing --cov-report=html
```

### Require 100% Coverage

```bash
python -m pytest unit/ -v --cov=src --cov-branch --cov-report=term-missing --cov-report=html --cov-fail-under=100
```

This command fails if the measured coverage falls below 100%.

The HTML report is generated at:

```text
htmlcov/index.html
```

Coverage results depend on the current source and tests. A 100% result is a testing target, not a guarantee that every possible behavior has been verified.

### Run Specific Tests

For example, to test the estimated total-time scheduler:

```bash
python -m pytest unit/schedulers/test_estimated_total_time_scheduler.py -v
```

To test the logger:

```bash
python -m pytest unit/utils/test_logger.py -v
```

---

## 11. Design Considerations and Limitations

### Separation of Responsibilities

The framework separates:

- Passenger request generation.
- Elevator construction.
- Passenger assignment.
- Elevator direction selection.
- Simulation execution.
- Results logging.
- Performance analysis.

This makes it possible to change individual algorithms while retaining the same simulation infrastructure.

### Scheduling Versus Direction Selection

Scheduling and direction selection solve different problems.

The scheduler determines **which elevator receives a passenger request**.

The direction heuristic determines **how an individual elevator chooses its direction of travel**.

These components can be configured independently.

### Approximate Scheduling Estimates

The estimated-wait-time, estimated-travel-time, and estimated-total-time schedulers use approximations rather than complete forward simulation.

In particular, the estimators do not fully predict:

- Future passenger arrivals.
- Capacity constraints during the predicted route.
- The exact passenger composition at pickup.
- Every intermediate stop and reversal.

Their estimates should therefore be interpreted as scheduling heuristics, not guaranteed passenger times.

### Elevator Transfers

Passenger journeys currently require a single elevator capable of serving both source and destination.

Transfers between elevators are not supported.

### Custom Elevator Configurations

Zoned and express elevators can be constructed programmatically, but the standard simulation command-line interface currently creates identical elevators.

### Future Extensions

Potential extensions include:

- Transfer-aware routing between elevator banks.
- Capacity-aware pickup-time prediction.
- More detailed route-based scheduling.
- Additional direction heuristics.
- More realistic traffic-generation models.
- Automated benchmarking of scheduling algorithms.
- Additional visualization and statistical analysis.

---

## Repository

Source code: https://github.com/saleem145/elevator_simulator

The project is intended as an extensible environment for studying elevator scheduling and passenger transportation performance.
