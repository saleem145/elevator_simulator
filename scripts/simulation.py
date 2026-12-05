import argparse

from src.create_elevators import create_identical_elevators
from src.utils.requests import load_requests
from src.utils.logger import write_results, print_statistics
from src.system import System


# --------------------------------------------------------
# Simulation entry point
# --------------------------------------------------------

def main():
    """
    Run the elevator simulation using command-line arguments.

    The script performs the following operations:

      1. Parse simulation configuration from the command line.
      2. Load passenger requests from a CSV file.
      3. Construct elevators using create_identical_elevators().
      4. Initialize System with the constructed elevators
         and the selected scheduling algorithm.
      5. Execute the simulation.
      6. Write elevator and passenger results to CSV files.
      7. Print summary statistics.

    Elevator construction is handled separately from System,
    allowing future support for heterogeneous elevators,
    including zoned and express elevators.

    The simulation logic is implemented in System.
    This script handles configuration, execution, and reporting.
    """

    # ----------------------------------------------------
    # Parse command-line arguments
    # ----------------------------------------------------

    parser = argparse.ArgumentParser(
        description="Run an elevator simulation"
    )

    # Input CSV file containing passenger requests.
    #
    # Expected columns:
    #   time, id, source, dest
    parser.add_argument(
        "--input",
        required=True
    )

    # Number of elevators to construct.
    parser.add_argument(
        "--elevators",
        type=int,
        default=3
    )

    # Total number of floors in the building.
    #
    # Floors are indexed from 0 to num_floors - 1.
    parser.add_argument(
        "--floors",
        type=int,
        default=52
    )

    # Maximum number of passengers each elevator
    # can carry simultaneously.
    parser.add_argument(
        "--capacity",
        type=int,
        default=4
    )

    # Direction-selection heuristic used by each elevator.
    #
    # Each Elevator creates its own heuristic instance.
    parser.add_argument(
        "--heuristic",
        type=str,
        default="nearest_request_heuristic"
    )

    # Elevator scheduling algorithm.
    #
    # The scheduler selects which elevator serves
    # each incoming passenger request.
    parser.add_argument(
        "--scheduler",
        type=str,
        default="round_robin_scheduler"
    )

    # Directory where simulation results will be written.
    #
    # One CSV file is generated per elevator.
    # Passenger results are written to passengers.csv.
    parser.add_argument(
        "--output",
        default="data/results",
        help="Directory for simulation output files"
    )

    # Parse command-line arguments.
    args = parser.parse_args()

    # ----------------------------------------------------
    # Load passenger requests
    # ----------------------------------------------------

    # Read the input CSV file and construct Passenger objects.
    #
    # Each passenger contains:
    #   - Passenger ID.
    #   - Source floor.
    #   - Destination floor.
    #   - Request time.
    #
    # System.run() handles validation and chronological sorting.
    requests = load_requests(args.input)

    # ----------------------------------------------------
    # Construct elevators
    # ----------------------------------------------------

    # Construct the requested number of identical elevators.
    #
    # All elevators share:
    #   - Passenger capacity.
    #   - Building floor count.
    #   - Direction-selection heuristic.
    #
    # Their initial floors are distributed approximately
    # evenly throughout the building.
    #
    # For example, four elevators in a 52-floor building
    # start at floors 0, 17, 34, and 51.
    #
    # Elevator creation is handled outside System so that
    # future configurations can include elevators with
    # different capacities, heuristics, and served floors.
    elevators = create_identical_elevators(
        num_elevators=args.elevators,
        num_floors=args.floors,
        capacity=args.capacity,
        heuristic=args.heuristic
    )

    # ----------------------------------------------------
    # Initialize elevator system
    # ----------------------------------------------------

    # System now receives the instantiated elevators.
    #
    # It no longer constructs elevators internally
    # or accepts capacity, num_elevators, and heuristic
    # as constructor arguments.
    #
    # The scheduler receives the elevator collection
    # and uses it to assign passenger requests.
    system = System(
        num_floors=args.floors,
        elevators=elevators,
        scheduler=args.scheduler
    )

    # ----------------------------------------------------
    # Run simulation
    # ----------------------------------------------------

    # Execute the simulation until all passenger requests
    # have been processed and all trips are completed.
    #
    # Returns:
    #
    # elevator_dfs:
    #     List of pandas DataFrames, one per elevator.
    #     Each DataFrame records elevator state at every
    #     simulation time step.
    #
    # passenger_df:
    #     DataFrame containing passenger assignments,
    #     pickup/dropoff timestamps, and trip durations.
    elevator_dfs, passenger_df = system.run(requests)

    # ----------------------------------------------------
    # Write simulation results
    # ----------------------------------------------------

    # Write elevator and passenger DataFrames to CSV files.
    #
    # Example:
    #   data/results/elevator_0.csv
    #   data/results/elevator_1.csv
    #   data/results/elevator_2.csv
    #   data/results/passengers.csv
    #
    # The number of elevator CSV files depends on --elevators.
    write_results(
        elevator_dfs,
        passenger_df,
        args.output
    )

    # ----------------------------------------------------
    # Print simulation statistics
    # ----------------------------------------------------

    # Calculate and display:
    #   - Total passengers.
    #   - Completed passengers.
    #   - Simulation duration.
    #   - Minimum, maximum, and average waiting time.
    #   - Minimum, maximum, and average travel time.
    #   - Minimum, maximum, and average total trip time.
    #
    # Reporting remains separate from System.
    print_statistics(
        elevator_dfs,
        passenger_df
    )


# --------------------------------------------------------
# Script entry point
# --------------------------------------------------------

# Execute main() only when this module is run directly
# or invoked using Python's -m option.
if __name__ == "__main__":
    main()
