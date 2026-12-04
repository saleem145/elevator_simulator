
from pathlib import Path


# --------------------------------------------------------
# Write simulation results
# --------------------------------------------------------

def write_results(elevator_dfs, passenger_df, output_dir):
    """
    Write elevator and passenger simulation results to CSV files.

    Each elevator produces a separate CSV file containing its
    state at every simulation time step.

    All passenger records are written to a single CSV file.

    Args:
        elevator_dfs: List of pandas DataFrames, one per elevator.
                      Each DataFrame contains elevator positions,
                      directions, occupancy, and passenger activity.

        passenger_df: DataFrame containing passenger requests,
                      elevator assignments, pickup/dropoff times,
                      and trip durations.

        output_dir: Directory where CSV files will be written.

    Output files:
        elevator_0.csv
        elevator_1.csv
        ...
        passengers.csv
    """

    # Convert the output directory to a Path object.
    # This supports both strings and Path objects.
    output_dir = Path(output_dir)

    # Create the output directory if it does not exist.
    # parents=True creates missing parent directories.
    # exist_ok=True prevents errors if it already exists.
    output_dir.mkdir(parents=True, exist_ok=True)

    # Write each elevator's simulation history to a
    # separate CSV file.
    for i, df in enumerate(elevator_dfs):

        filename = output_dir / f"elevator_{i}.csv"

        # Exclude the pandas row index from the CSV output.
        df.to_csv(filename, index=False)

    # Write all passenger records to a single CSV file.
    passenger_df.to_csv(
        output_dir / "passengers.csv",
        index=False
    )


# --------------------------------------------------------
# Print simulation statistics
# --------------------------------------------------------

def print_statistics(elevator_dfs, passenger_df):
    """
    Calculate and print summary statistics for the simulation.

    Statistics include:
      - Total number of passengers.
      - Number of completed passenger trips.
      - Total simulation time.
      - Minimum, maximum, and average waiting time.
      - Minimum, maximum, and average travel time.
      - Minimum, maximum, and average total trip time.

    Only completed passenger trips are included in the
    waiting, travel, and total time statistics.

    Args:
        elevator_dfs: List of elevator simulation DataFrames.
                      Used to determine simulation duration.

        passenger_df: DataFrame containing passenger lifecycle
                      timestamps and trip durations.

    The function prints statistics to standard output.
    It does not modify the input DataFrames.
    """

    print("\nSimulation Statistics")
    print("---------------------")

    # ----------------------------------------------------
    # Passenger counts
    # ----------------------------------------------------

    # Every row in passenger_df represents one passenger.
    print(
        "Total passengers:",
        len(passenger_df)
    )

    # A passenger is considered completed if a dropoff
    # timestamp has been recorded.
    #
    # notna() selects rows where dropoff_time is not missing.
    completed = passenger_df[
        passenger_df["dropoff_time"].notna()
    ]

    print(
        "Completed passengers:",
        len(completed)
    )

    # ----------------------------------------------------
    # Simulation duration
    # ----------------------------------------------------

    # Each elevator DataFrame contains one row per
    # simulation time step.
    #
    # All elevators are updated at every time step,
    # so their DataFrames normally have equal lengths.
    #
    # The maximum length is used as the simulation duration.
    # If no elevator DataFrames exist, duration is zero.
    simulation_time = (
        max(len(df) for df in elevator_dfs)
        if elevator_dfs else 0
    )

    print(
        "Simulation time:",
        simulation_time
    )

    # ----------------------------------------------------
    # Passenger timing statistics
    # ----------------------------------------------------

    # Calculate statistics for:
    #
    # wait_time:
    #     Time from request until pickup.
    #
    # travel_time:
    #     Time from pickup until dropoff.
    #
    # total_time:
    #     Time from request until dropoff.
    #
    # For completed passengers:
    #     total_time = wait_time + travel_time

    for column in (
        "wait_time",
        "travel_time",
        "total_time"
    ):

        # Select the timing column for completed passengers.
        #
        # dropna() excludes missing values from calculations.
        values = completed[column].dropna()

        print(f"\n{column}:")

        # Handle simulations with no completed passengers.
        if values.empty:

            print("  Minimum: None")
            print("  Maximum: None")
            print("  Average: None")

        else:

            # Shortest recorded duration.
            print(
                "  Minimum:",
                values.min()
            )

            # Longest recorded duration.
            print(
                "  Maximum:",
                values.max()
            )

            # Arithmetic mean across completed passengers.
            print(
                "  Average:",
                values.mean()
            )
