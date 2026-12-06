import argparse

from src.create_elevators import create_identical_elevators
from src.utils.requests import load_requests
from src.utils.logger import write_results, print_statistics
from src.schedulers import get_scheduler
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
      4. Resolve and instantiate the selected scheduler.
      5. Initialize System with the elevators and scheduler.
      6. Execute the simulation.
      7. Write all elevator positions to a single CSV file.
      8. Print passenger summary statistics.

    Elevator construction is handled separately from System,
    allowing future support for heterogeneous elevators,
    including zoned and express elevators.

    Scheduler construction is also handled outside System.

    System receives an instantiated BaseScheduler object
    and attaches itself using scheduler.set_system().

    The simulation logic is implemented in System.

    This script handles configuration, execution, and reporting.

    Output:
        A single CSV file containing:
          - Simulation time.
          - Position of each elevator at every time step.

        Passenger statistics are printed to standard output.
        They are not written to a separate CSV file.
    """

    # ----------------------------------------------------
    # Parse command-line arguments
    # ----------------------------------------------------

    parser = argparse.ArgumentParser(
        description="Run an elevator simulation"
    )

    # ----------------------------------------------------
    # Input passenger requests
    # ----------------------------------------------------

    # Input CSV file containing passenger requests.
    #
    # Expected columns:
    #   time, id, source, dest
    parser.add_argument(
        "--input",
        required=True,
        help="Input CSV file containing passenger requests"
    )

    # ----------------------------------------------------
    # Number of elevators
    # ----------------------------------------------------

    parser.add_argument(
        "--elevators",
        type=int,
        default=3,
        help="Number of elevators (default: 3)"
    )

    # ----------------------------------------------------
    # Number of floors
    # ----------------------------------------------------

    # Floors are indexed from 0 to num_floors - 1.
    parser.add_argument(
        "--floors",
        type=int,
        default=52,
        help="Number of building floors (default: 52)"
    )

    # ----------------------------------------------------
    # Elevator capacity
    # ----------------------------------------------------

    parser.add_argument(
        "--capacity",
        type=int,
        default=4,
        help="Maximum passenger capacity per elevator (default: 4)"
    )

    # ----------------------------------------------------
    # Direction-selection heuristic
    # ----------------------------------------------------

    # Each Elevator creates its own heuristic instance.
    #
    # Supported heuristics:
    #   - nearest_request_heuristic
    #   - longest_waiting_passenger_heuristic
    parser.add_argument(
        "--heuristic",
        type=str,
        default="nearest_request_heuristic",
        help="Elevator direction-selection heuristic"
    )

    # ----------------------------------------------------
    # Elevator scheduling algorithm
    # ----------------------------------------------------

    # The scheduler determines which eligible elevator
    # receives each incoming passenger request.
    #
    # Supported schedulers:
    #   - round_robin_scheduler
    #   - least_recently_assigned_scheduler
    #   - estimated_wait_time_scheduler
    #   - estimated_travel_time_scheduler
    #   - estimated_total_time_scheduler
    #   - estimated_max_wait_time_scheduler
    #   - estimated_total_wait_time_scheduler
    #   - onboard_passenger_count_scheduler
    #   - waiting_passenger_count_scheduler
    #
    # The scheduler name is resolved using get_scheduler().
    #
    # The scheduler is instantiated without System.
    #
    # System.__init__() subsequently calls
    # scheduler.set_system(self).
    parser.add_argument(
        "--scheduler",
        type=str,
        default="round_robin_scheduler",
        help="Passenger assignment scheduling algorithm"
    )

    # ----------------------------------------------------
    # Output CSV filename
    # ----------------------------------------------------

    # Write all elevator positions to a single CSV file.
    #
    # Example:
    #   data/elevator_positions.csv
    #
    # The output contains one row per simulation time step
    # and one column per elevator.
    #
    # The parent directory is created automatically
    # by write_results() if it does not exist.
    parser.add_argument(
        "--output",
        default="data/elevator_positions.csv",
        help="Output CSV filename for all elevator positions"
    )

    # ----------------------------------------------------
    # Parse arguments
    # ----------------------------------------------------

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
    # System.run() handles chronological sorting.
    requests = load_requests(args.input)

    # ----------------------------------------------------
    # Construct elevators
    # ----------------------------------------------------

    # Construct the requested number of identical elevators.
    #
    # All elevators share:
    #   - Passenger capacity.
    #   - Served floors.
    #   - Direction-selection heuristic.
    #
    # Each elevator serves every floor in the building.
    #
    # Initial floors are distributed approximately evenly
    # throughout the building.
    #
    # For example, four elevators in a 52-floor building
    # start at floors:
    #
    #   0, 17, 34, 51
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
    # Resolve scheduler class
    # ----------------------------------------------------

    # Convert the scheduler name supplied on the
    # command line into its implementation class.
    #
    # get_scheduler() returns:
    #
    #   - The scheduler class if recognized.
    #   - None if the name is unsupported.
    scheduler_class = get_scheduler(args.scheduler)

    # Reject unsupported scheduler names.
    if scheduler_class is None:
        parser.error(
            f"Unknown scheduler: {args.scheduler}"
        )

    # ----------------------------------------------------
    # Instantiate scheduler
    # ----------------------------------------------------

    # Construct the scheduler without a System reference.
    #
    # BaseScheduler.__init__() initializes:
    #
    #   self.system = None
    #
    # System will attach itself later.
    scheduler = scheduler_class()

    # ----------------------------------------------------
    # Initialize elevator system
    # ----------------------------------------------------

    # System receives:
    #   - The instantiated elevator collection.
    #   - The instantiated scheduler object.
    #
    # System validates the scheduler and calls:
    #
    #   scheduler.set_system(self)
    #
    # This allows the scheduler to access:
    #   - System.elevators
    #   - System.current_time
    #   - System.eligible_elevators()
    #
    # System does not construct schedulers internally.
    system = System(
        elevators=elevators,
        scheduler=scheduler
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
    #
    #     Each DataFrame records elevator state at every
    #     simulation time step.
    #
    # passenger_df:
    #     DataFrame containing passenger assignments,
    #     pickup/dropoff timestamps, and trip durations.
    elevator_dfs, passenger_df = system.run(requests)

    # ----------------------------------------------------
    # Write elevator positions
    # ----------------------------------------------------

    # Write all elevator positions to a single CSV file.
    #
    # Example output:
    #
    #   time,elevator_0,elevator_1,elevator_2
    #   0,0,10,19
    #   1,1,10,18
    #   2,2,9,17
    #
    # The output file contains only elevator positions.
    # Passenger data is not written to CSV.
    write_results(
        elevator_dfs,
        args.output
    )

    # ----------------------------------------------------
    # Print passenger statistics
    # ----------------------------------------------------

    # Calculate and display:
    #   - Total passengers.
    #   - Completed passengers.
    #   - Minimum, maximum, and average waiting time.
    #   - Minimum, maximum, and average travel time.
    #   - Minimum, maximum, and average total trip time.
    #
    # Reporting remains separate from System.
    print_statistics(
        passenger_df
    )


# --------------------------------------------------------
# Script entry point
# --------------------------------------------------------

# Execute main() only when this module is run directly
# or invoked using Python's -m option.
#
# Importing this module does not automatically
# execute the simulation.
if __name__ == "__main__":
    main()
