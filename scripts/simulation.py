import argparse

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
      3. Initialize the elevator system with the selected
         scheduler and direction heuristic.
      4. Execute the simulation.
      5. Write elevator and passenger results to CSV files.
      6. Print summary statistics.

    The simulation logic is implemented in System.
    This script is responsible only for configuration,
    execution, and reporting.
    """

    # ----------------------------------------------------
    # Parse command-line arguments
    # ----------------------------------------------------

    # Create the command-line argument parser.
    parser = argparse.ArgumentParser(
        description="Run an elevator simulation"
    )

    # Input CSV file containing passenger requests.
    #
    # Expected columns:
    #   time, id, source, dest
    #
    # This argument is required.
    parser.add_argument(
        "--input",
        required=True
    )

    # Number of elevators in the simulated building.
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
    # The heuristic determines which direction an elevator
    # should travel when it has no onboard passengers.
    #
    # The name is resolved to a heuristic implementation
    # by the Elevator class.
    parser.add_argument(
        "--heuristic",
        type=str,
        default="nearest_request_heuristic"
    )

    # Elevator scheduling algorithm.
    #
    # The scheduler determines which elevator is assigned
    # to each incoming passenger request.
    #
    # The name is resolved to a scheduler implementation
    # by the System class.
    parser.add_argument(
        "--scheduler",
        type=str,
        default="round_robin_scheduler"
    )

    # Directory where simulation results will be written.
    #
    # Each elevator produces a separate CSV file.
    # Passenger results are written to passengers.csv.
    #
    # The output directory is created automatically
    # by write_results() if it does not exist.
    parser.add_argument(
        "--output",
        default="data/results",
        help="Directory for simulation output files"
    )

    # Parse the command-line arguments.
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
    # Request validation and chronological sorting
    # are handled by System.run().
    requests = load_requests(args.input)

    # ----------------------------------------------------
    # Initialize elevator system
    # ----------------------------------------------------

    # Create the elevator system using the configuration
    # supplied through the command line.
    #
    # System constructs the elevators and initializes
    # the selected scheduling algorithm.
    #
    # Each elevator creates its own direction heuristic.
    system = System(
        capacity=args.capacity,
        num_floors=args.floors,
        num_elevators=args.elevators,
        heuristic=args.heuristic,
        scheduler=args.scheduler
    )

    # ----------------------------------------------------
    # Run simulation
    # ----------------------------------------------------

    # Execute the simulation until all passenger requests
    # have been processed and all trips are completed.
    #
    # The simulation returns:
    #
    # elevator_dfs:
    #     A list of pandas DataFrames, one per elevator.
    #     Each DataFrame records the elevator's state
    #     at every simulation time step.
    #
    # passenger_df:
    #     A pandas DataFrame containing all passenger
    #     assignments, pickup/dropoff times, and trip durations.
    elevator_dfs, passenger_df = system.run(requests)

    # ----------------------------------------------------
    # Write simulation results
    # ----------------------------------------------------

    # Save the simulation results to CSV files.
    #
    # Example output:
    #   data/results/elevator_0.csv
    #   data/results/elevator_1.csv
    #   data/results/elevator_2.csv
    #   data/results/passengers.csv
    #
    # The number of elevator files depends on --elevators.
    write_results(
        elevator_dfs,
        passenger_df,
        args.output
    )

    # ----------------------------------------------------
    # Print simulation statistics
    # ----------------------------------------------------

    # Calculate and display summary statistics, including:
    #
    #   - Total passengers.
    #   - Completed passengers.
    #   - Simulation duration.
    #   - Minimum, maximum, and average waiting time.
    #   - Minimum, maximum, and average travel time.
    #   - Minimum, maximum, and average total trip time.
    #
    # Statistics are calculated from the returned DataFrames,
    # keeping reporting logic separate from System.
    print_statistics(
        elevator_dfs,
        passenger_df
    )


# --------------------------------------------------------
# Script entry point
# --------------------------------------------------------

# Execute main() only when this module is run directly
# or invoked using Python's -m option.
#
# Importing this module from another Python file
# will not automatically execute the simulation.
if __name__ == "__main__":
    main()
