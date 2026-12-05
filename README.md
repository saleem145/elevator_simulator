# Elevator Simulator

A Python-based elevator simulation framework for evaluating elevator scheduling algorithms and direction-selection heuristics.

The simulator generates synthetic passenger requests, assigns passengers to elevators, simulates elevator movement, and records passenger waiting times, travel times, and elevator activity.

The framework supports different scheduling algorithms and is designed to accommodate identical, zoned, and express elevator configurations.

## Getting Started

Run all commands from the root directory of the `elevator_simulator` project.

### Prerequisites

- Python 3
- pandas
- pytest and pytest-cov (for running unit tests and measuring coverage)

Install the required packages:

```bash
python -m pip install pandas pytest pytest-cov
```

Create the data directory if it does not exist:

```bash
mkdir -p data
```

## 1. Generate Synthetic Passenger Requests

The first step is to generate a CSV file containing synthetic passenger requests.

Run:

```bash
python -m scripts.generate_requests --passengers 100 --floors 20 --duration 100 --seed 42 --output data/requests.csv
```

This generates 100 passenger requests for a 20-floor building, with request arrival times distributed over 100 simulation time steps.

### Command-Line Arguments

| Argument | Description | Default |
|---|---|---|
| `--passengers` | Number of passenger requests to generate | 100 |
| `--floors` | Number of floors in the building | 20 |
| `--duration` | Number of time steps over which requests arrive | 100 |
| `--seed` | Optional random seed for reproducibility | None |
| `--floor_probability` | Probability assigned to floor 0 during weighted floor selection | None (uniform) |
| `--output` | Output CSV filename | `requests.csv` |

### Passenger Request Format

The generator produces a CSV file with the following columns:

| Column | Description |
|---|---|
| `time` | Simulation time when the passenger requests service |
| `id` | Unique passenger identifier |
| `source` | Floor where the passenger requests pickup |
| `dest` | Passenger's destination floor |

Example:

```csv
time,id,source,dest
0,passenger12,3,15
1,passenger7,0,12
2,passenger25,18,4
```

The example illustrates the CSV format; it is not the exact output of the command above.

Requests are sorted chronologically by arrival time. Source and destination floors are always different.

### Uniform Floor Distribution

By default, every floor is equally likely to be selected.

For a 20-floor building, each floor has a 5% probability during an unconditioned uniform floor draw.

Example:

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --output data/requests_uniform.csv
```

When `--floor_probability` is omitted, the generator preserves the original random-number sequence for the same seed and generation parameters.

### Weighted Floor Distribution

The optional `--floor_probability` argument allows floor 0 to receive a higher or lower selection probability.

For example:

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --floor_probability 0.7 --output data/requests_weighted.csv
```

This assigns floor 0 a 70% probability during each initial floor-selection draw. The remaining 30% is distributed uniformly among floors 1–19.

This can be used to simulate buildings with substantial lobby traffic.

The probability must satisfy:

```text
0 <= floor_probability < 1
```

A value of 1 is rejected. A value of 0 is also rejected for a two-floor building when generating passengers.

**Note:** Destination selection excludes the source floor. Therefore, the final distribution of trip endpoints differs from the unconditioned sampling probabilities.

### Reproducibility

Providing a random seed makes request generation reproducible.

For example, running the same command twice with `--seed 42` and identical parameters produces the same passenger requests.

This is useful when comparing different scheduling algorithms under identical traffic conditions.

## 2. Run the Elevator Simulation

After generating passenger requests, run the simulation:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --output data/results
```

This creates four identical elevators, each with capacity for eight passengers, in a 20-floor building.

The simulator reads the passenger requests, assigns them to elevators, advances the simulation, and writes the results to CSV files.

### Command-Line Arguments

| Argument | Description | Default |
|---|---|---|
| `--input` | Input CSV file containing passenger requests | Required |
| `--elevators` | Number of elevators | 3 |
| `--floors` | Number of building floors | 52 |
| `--capacity` | Maximum passengers per elevator | 4 |
| `--heuristic` | Elevator direction-selection heuristic | `nearest_request_heuristic` |
| `--scheduler` | Passenger assignment algorithm | `round_robin_scheduler` |
| `--output` | Directory for simulation output files | `data/results` |

### Elevator Initialization

The simulation script constructs elevators using:

```python
create_identical_elevators(
    num_elevators=args.elevators,
    num_floors=args.floors,
    capacity=args.capacity,
    heuristic=args.heuristic
)
```

All elevators have identical capacities, served floors, and direction-selection heuristics.

Their initial positions are distributed approximately evenly throughout the building.

For example, four elevators in a 20-floor building start at:

```text
Elevator 0: Floor 0
Elevator 1: Floor 6
Elevator 2: Floor 12
Elevator 3: Floor 19
```

The simulator then initializes `System` with the constructed elevator collection and selected scheduler.

### Available Scheduling Algorithms

The `--scheduler` argument controls which elevator receives each incoming passenger request.

| Scheduler | Description |
|---|---|
| `round_robin_scheduler` | Assigns passengers to the next eligible elevator in circular order |
| `least_recently_assigned_scheduler` | Assigns passengers to the eligible elevator that was assigned a passenger least recently |
| `estimated_wait_time_scheduler` | Assigns passengers to the eligible elevator with the shortest estimated pickup time |

#### Round Robin

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler round_robin_scheduler --output data/results_round_robin
```

#### Least Recently Assigned

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler least_recently_assigned_scheduler --output data/results_least_recently_assigned
```

#### Estimated Wait Time

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_wait_time_scheduler --output data/results_estimated_wait_time
```

Each algorithm uses the same input data but a different passenger assignment strategy.

### Available Direction Heuristics

The `--heuristic` argument controls how an elevator determines its direction of travel.

| Heuristic | Description |
|---|---|
| `nearest_request_heuristic` | When no higher-priority direction rule applies, moves toward the nearest waiting request |
| `longest_waiting_passenger_heuristic` | When no higher-priority direction rule applies, moves toward the passenger who has waited longest |

Both heuristics prioritize current-floor requests and continuing in the current direction when applicable.

Example:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --heuristic longest_waiting_passenger_heuristic --scheduler estimated_wait_time_scheduler --output data/results_longest_waiting
```

## 3. Simulation Output

The `--output` argument specifies a directory, not an individual CSV filename.

For a simulation containing four elevators, the output directory contains:

```text
data/results/
    elevator_0.csv
    elevator_1.csv
    elevator_2.csv
    elevator_3.csv
    passengers.csv
```

### Elevator Output Files

Each elevator produces a separate CSV file containing its state at every recorded simulation time step.

| Column | Description |
|---|---|
| `time` | Simulation time |
| `floor` | Elevator's current floor |
| `direction` | Direction of travel: UP (1), DOWN (-1), or IDLE (0) |
| `onboard_count` | Number of passengers onboard |
| `waiting_up_count` | Number of assigned passengers waiting to travel upward |
| `waiting_down_count` | Number of assigned passengers waiting to travel downward |
| `boarded_count` | Number of passengers boarding during the time step |
| `dropped_off_count` | Number of passengers dropped off during the time step |

### Passenger Output File

The `passengers.csv` file contains one row per passenger.

| Column | Description |
|---|---|
| `passenger_id` | Unique passenger identifier |
| `elevator_id` | Elevator assigned to the passenger |
| `request_time` | Time when service was requested |
| `source` | Pickup floor |
| `destination` | Destination floor |
| `pickup_time` | Time when the passenger boarded |
| `dropoff_time` | Time when the passenger exited |
| `wait_time` | Time between request and pickup |
| `travel_time` | Time between pickup and dropoff |
| `total_time` | Total time between request and dropoff |

The simulation also prints summary statistics, including the number of completed passengers and minimum, average, and maximum waiting, travel, and total journey times.

## 4. Comparing Scheduling Algorithms

To compare algorithms fairly, generate the passenger requests once and reuse the same input file.

For example:

```bash
python -m scripts.generate_requests --passengers 1000 --floors 20 --duration 500 --seed 42 --output data/requests.csv
```

Then run each scheduler using identical elevator configurations:

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler round_robin_scheduler --output data/round_robin
```

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler least_recently_assigned_scheduler --output data/least_recently_assigned
```

```bash
python -m scripts.simulation --input data/requests.csv --elevators 4 --floors 20 --capacity 8 --scheduler estimated_wait_time_scheduler --output data/estimated_wait_time
```

Compare the resulting `passengers.csv` files to evaluate passenger waiting times, travel times, and total journey times.

## 5. Running Unit Tests

Run all unit tests:

```bash
python -m pytest unit/ -v
```

Run all tests with line and branch coverage, requiring 100% measured coverage:

```bash
python -m pytest unit/ -v --cov=src --cov-branch --cov-report=term-missing --cov-report=html --cov-fail-under=100
```

The HTML coverage report is generated in:

```text
htmlcov/index.html
```

## 6. Current Limitations

The command-line simulation currently creates identical elevators using `create_identical_elevators()`.

The codebase also provides factory functions for zoned and express elevator configurations, but the simulation CLI has not yet been extended to select those configurations.

Passenger journeys must be serviceable by a single elevator. Transfers between elevators are not currently supported.

The estimated-wait-time scheduler uses an approximate travel-time model and does not fully account for intermediate stops or elevator capacity constraints.
