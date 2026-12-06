
from pathlib import Path

import pandas as pd


# --------------------------------------------------------
# Write simulation results
# --------------------------------------------------------

def write_results(elevator_dfs, output_file):
    """
    Write elevator positions to a single CSV file.

    The output contains:
      - One row per simulation time step.
      - One column containing the simulation time.
      - One column per elevator containing its floor.

    Example:

        time,elevator_0,elevator_1,elevator_2
        0,0,10,19
        1,1,10,18
        2,2,9,17

    Args:
        elevator_dfs:
            List of pandas DataFrames, one per elevator.

            Each DataFrame must contain:
              - time: Simulation timestamp.
              - floor: Elevator position at that timestamp.

            All elevator DataFrames must contain matching
            simulation timestamps in the same order.

        output_file:
            Filename of the output CSV file.

            Both strings and Path objects are supported.

    Returns:
        None.

    Raises:
        ValueError:
            If no elevator DataFrames are provided,
            required columns are missing, or elevator
            timestamps are inconsistent.
    """

    # ----------------------------------------------------
    # Validate elevator data
    # ----------------------------------------------------

    # At least one elevator is required to generate
    # a meaningful positions log.
    if not elevator_dfs:
        raise ValueError(
            "At least one elevator DataFrame is required"
        )

    # Verify that every elevator DataFrame contains
    # the required columns.
    for df in elevator_dfs:

        if not {"time", "floor"}.issubset(df.columns):
            raise ValueError(
                "Elevator DataFrame must contain "
                "time and floor columns"
            )

    # ----------------------------------------------------
    # Establish simulation timeline
    # ----------------------------------------------------

    # Use the first elevator's timestamps as the
    # reference simulation timeline.
    #
    # Reset the index to ensure that the DataFrames
    # can be combined by row position rather than
    # their original pandas indices.
    reference_times = (
        elevator_dfs[0]["time"].reset_index(drop=True)
    )

    # ----------------------------------------------------
    # Validate matching timestamps
    # ----------------------------------------------------

    # All elevators are updated during each simulation
    # time step, so their recorded timestamps should match.
    #
    # Verify that each elevator has exactly the same
    # timestamps in exactly the same order.
    for df in elevator_dfs[1:]:

        times = (
            df["time"].reset_index(drop=True)
        )

        if not times.equals(reference_times):
            raise ValueError(
                "Elevator DataFrames must have "
                "matching simulation timestamps"
            )

    # ----------------------------------------------------
    # Construct combined positions DataFrame
    # ----------------------------------------------------

    # Create the output DataFrame with simulation time.
    positions_df = pd.DataFrame({
        "time": reference_times
    })

    # Add one column for each elevator.
    #
    # Each column records the elevator's floor
    # at every simulation time step.
    #
    # Example:
    #
    #   time  elevator_0  elevator_1
    #     0       0           10
    #     1       1           10
    #     2       2            9
    for i, df in enumerate(elevator_dfs):

        positions_df[f"elevator_{i}"] = (
            df["floor"].reset_index(drop=True)
        )

    # ----------------------------------------------------
    # Prepare output filename
    # ----------------------------------------------------

    # Convert the output filename to a Path object.
    #
    # This supports both string paths and Path objects.
    output_file = Path(output_file)

    # Create the parent directory if it does not exist.
    #
    # parents=True creates missing parent directories.
    # exist_ok=True avoids errors if the directory exists.
    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ----------------------------------------------------
    # Write positions to CSV
    # ----------------------------------------------------

    # Write a single CSV file containing the positions
    # of all elevators at every simulation time step.
    #
    # index=False prevents pandas from writing
    # its internal row index as an additional column.
    positions_df.to_csv(
        output_file,
        index=False
    )


# --------------------------------------------------------
# Print simulation statistics
# --------------------------------------------------------

def print_statistics(passenger_df):
    """
    Calculate and print summary statistics for the simulation.

    Statistics include:
      - Total number of passengers.
      - Number of completed passenger trips.
      - Minimum, maximum, and average waiting time.
      - Minimum, maximum, and average travel time.
      - Minimum, maximum, and average total trip time.

    Only completed passenger trips are included in the
    waiting, travel, and total time statistics.

    Args:
        passenger_df:
            DataFrame containing passenger lifecycle
            timestamps and trip durations.

    Returns:
        None.

    The function prints statistics to standard output.
    It does not modify the input DataFrame.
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
    #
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

        # ------------------------------------------------
        # Handle missing timing data
        # ------------------------------------------------

        # If no completed passengers have valid values
        # for the selected metric, print None.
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
