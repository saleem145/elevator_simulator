import matplotlib.pyplot as plt
import numpy as np

def plot_elevators(*elevator_dfs): # pragma: no cover
    """
    Plot elevator simulation results for one or two simulations.

    Each argument is a list of DataFrames, one per elevator.

    Creates three rows of subplots:
      1. Elevator floor versus simulation time.
      2. Onboard passenger count versus simulation time.
      3. Net change in onboard passengers versus simulation time.

    Layout:
      - One simulation: 3 rows x 1 column.
      - Two simulations: 3 rows x 2 columns.

    Each elevator is assigned a consistent color across
    all plots using Matplotlib's tab10 color palette.

    Args:
        *elevator_dfs: One or two lists of elevator DataFrames.

    Raises:
        ValueError: If the number of arguments is not 1 or 2.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    num_simulations = len(elevator_dfs)

    if num_simulations not in (1, 2):
        raise ValueError(
            "Must provide one or two sets of elevator DataFrames"
        )

    # --------------------------------------------------------
    # Create subplot grid
    # --------------------------------------------------------

    # Always use three rows.
    # Number of columns equals number of simulations.
    fig, axes = plt.subplots(
        3,
        num_simulations,
        figsize=(7 * num_simulations, 12),
        sharex="col",
        sharey="row",
        squeeze=False
    )

    # squeeze=False ensures axes is always a 2D array,
    # even when there is only one simulation.

    # Use a palette with ten distinct colors.
    colors = plt.get_cmap("tab10")

    # --------------------------------------------------------
    # Plot each simulation
    # --------------------------------------------------------

    for col, simulation_dfs in enumerate(elevator_dfs):

        # Each column represents one simulation.
        for i, elevator_df in enumerate(simulation_dfs):

            # Assign the same color to elevator i
            # across all simulations and subplots.
            color = colors(i % 10)

            # Calculate net change in onboard passengers.
            change = (
                elevator_df["boarded_count"]
                - elevator_df["dropped_off_count"]
            )

            # ------------------------------------------------
            # Row 1: Elevator floor
            # ------------------------------------------------

            axes[0, col].plot(
                elevator_df["time"],
                elevator_df["floor"],
                color=color,
                label=f"Elevator {i}"
            )

            # ------------------------------------------------
            # Row 2: Onboard passenger count
            # ------------------------------------------------

            axes[1, col].plot(
                elevator_df["time"],
                elevator_df["onboard_count"],
                color=color,
                label=f"Elevator {i}"
            )

            # ------------------------------------------------
            # Row 3: Net change in onboard passengers
            # ------------------------------------------------

            axes[2, col].plot(
                elevator_df["time"],
                change,
                color=color,
                label=f"Elevator {i}"
            )

        # ----------------------------------------------------
        # Configure column titles and labels
        # ----------------------------------------------------

        axes[0, col].set_title(
            f"Simulation {col + 1}: Elevator Floor vs Time"
        )

        axes[1, col].set_title(
            f"Simulation {col + 1}: Onboard Passengers vs Time"
        )

        axes[2, col].set_title(
            f"Simulation {col + 1}: Change in Passengers vs Time"
        )

        # Label the time axis at the bottom of each column.
        axes[2, col].set_xlabel("Simulation Time")

        # Show the elevator legend at the top of each column.
        axes[0, col].legend()

    # --------------------------------------------------------
    # Configure row labels and grid lines
    # --------------------------------------------------------

    # Only the left column needs y-axis labels because
    # the corresponding rows share the same y-axis scale.
    axes[0, 0].set_ylabel("Floor")
    axes[1, 0].set_ylabel("Onboard Count")
    axes[2, 0].set_ylabel("Change in Passengers")

    # Add grid lines to every subplot.
    for ax in axes.flat:
        ax.grid(True)

    # --------------------------------------------------------
    # Display figure
    # --------------------------------------------------------

    plt.tight_layout()
    plt.show()


def plot_passengers(*passenger_dfs, bins=30):  # pragma: no cover
    """
    Plot passenger timing histograms for one or two simulations.

    Creates three rows of histograms:
      1. Passenger waiting time.
      2. Passenger travel time.
      3. Passenger total time.

    Layout:
      - One simulation: 3 rows x 1 column.
      - Two simulations: 3 rows x 2 columns.

    Each column represents one simulation.

    Args:
        *passenger_dfs: One or two passenger DataFrames.
        bins: Number of histogram bins (default 30).

    Missing timing values are excluded.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    num_simulations = len(passenger_dfs)

    if num_simulations not in (1, 2):
        raise ValueError(
            "Must provide one or two passenger DataFrames"
        )

    # Timing columns and corresponding subplot titles.
    columns = [
        ("wait_time", "Passenger Waiting Time"),
        ("travel_time", "Passenger Travel Time"),
        ("total_time", "Passenger Total Time")
    ]

    # --------------------------------------------------------
    # Create subplot grid
    # --------------------------------------------------------

    # Number of rows is always three.
    # Number of columns depends on the number of simulations.
    #
    # squeeze=False ensures axes is always a 2D array.
    fig, axes = plt.subplots(
        3,
        num_simulations,
        figsize=(7 * num_simulations, 12),
        sharex="row",
        sharey="row",
        squeeze=False
    )

    # --------------------------------------------------------
    # Generate histograms
    # --------------------------------------------------------

    for col, passenger_df in enumerate(passenger_dfs):

        # Each column represents one simulation.
        for row, (column, title) in enumerate(columns):

            ax = axes[row, col]

            # Remove missing timing values.
            values = passenger_df[column].dropna()

            # Plot histogram.
            ax.hist(
                values,
                bins=bins,
                edgecolor="black",
                alpha=0.7
            )

            # Add a vertical line showing the mean.
            if not values.empty:

                mean_value = values.mean()
                max_value = values.max()

                ax.axvline(
                    mean_value,
                    color="red",
                    linestyle="--",
                    linewidth=2,
                    label=f"Mean: {mean_value:.2f}"
                )

                ax.axvline(
                    max_value,
                    color="red",
                    linestyle="--",
                    linewidth=2,
                    label=f"Max: {max_value:.2f}"
                )

                ax.legend()

            # Configure subplot title.
            ax.set_title(
                f"Simulation {col + 1}: {title}"
            )

            # Only the left column needs a y-axis label.
            if col == 0:
                ax.set_ylabel("Number of Passengers")

            # Label the horizontal axis.
            ax.set_xlabel("Time (Simulation Steps)")

            # Add grid lines.
            ax.grid(True, alpha=0.3)

    # --------------------------------------------------------
    # Display figure
    # --------------------------------------------------------

    plt.tight_layout()
    plt.show()


def plot_travel_distance_vs_time(*passenger_dfs):  # pragma: no cover
    """
    Plot passenger travel distance versus travel time
    for one or two simulations.

    Travel distance is measured in floors:

        abs(destination - source)

    Each point represents one completed passenger trip.

    Layout:
      - One simulation: 1 row x 1 column.
      - Two simulations: 1 row x 2 columns.

    Both plots share the same x-axis and y-axis scales,
    allowing direct comparison between simulations.

    Args:
        *passenger_dfs: One or two passenger DataFrames.

    Raises:
        ValueError: If the number of DataFrames is not 1 or 2.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    num_simulations = len(passenger_dfs)

    if num_simulations not in (1, 2):
        raise ValueError(
            "Must provide one or two passenger DataFrames"
        )

    # --------------------------------------------------------
    # Create subplot grid
    # --------------------------------------------------------

    # Each simulation gets its own column.
    #
    # sharex=True and sharey=True ensure that both
    # simulations use identical axis scales.
    #
    # squeeze=False ensures axes is always a 2D array,
    # even when only one simulation is provided.
    fig, axes = plt.subplots(
        1,
        num_simulations,
        figsize=(7 * num_simulations, 6),
        sharex=True,
        sharey=True,
        squeeze=False
    )

    # --------------------------------------------------------
    # Plot each simulation
    # --------------------------------------------------------

    for col, passenger_df in enumerate(passenger_dfs):

        # Select the subplot for this simulation.
        ax = axes[0, col]

        # Exclude passengers who have not completed their trip.
        #
        # A completed passenger has a recorded dropoff time.
        completed = passenger_df[
            passenger_df["dropoff_time"].notna()
        ]

        # Calculate the number of floors travelled.
        #
        # Absolute value ensures both upward and downward
        # trips have positive travel distances.
        distance = (
            completed["destination"]
            - completed["source"]
        ).abs()

        # Retrieve the corresponding travel times.
        travel_time = completed["travel_time"]

        # Plot each completed passenger as a point.
        ax.scatter(
            distance,
            travel_time,
            s=15,
            alpha=0.5
        )

        # ----------------------------------------------------
        # Configure subplot
        # ----------------------------------------------------

        ax.set_title(
            f"Simulation {col + 1}: Travel Distance vs Time"
        )

        ax.set_xlabel("Travel Distance (Floors)")

        # Only the first subplot needs a y-axis label.
        if col == 0:
            ax.set_ylabel("Travel Time (Simulation Steps)")

        ax.grid(True)

    # --------------------------------------------------------
    # Display figure
    # --------------------------------------------------------

    plt.tight_layout()
    plt.show()
    

def plot_wait_time_lorenz(*passenger_dfs):  # pragma: no cover
    """
    Plot Lorenz curves for passenger waiting times
    for one or two simulations.

    Each argument is a passenger DataFrame containing
    the 'wait_time' column.

    The Lorenz curve shows:
      - X-axis: Cumulative fraction of passengers,
                sorted by increasing waiting time.
      - Y-axis: Cumulative fraction of total waiting time.

    A diagonal line represents perfect equality,
    where all passengers experience identical waiting times.

    The Gini coefficient measures waiting-time inequality:

        Gini = 1 - 2 * area_under_lorenz_curve

    Layout:
      - One simulation: 1 row x 1 column.
      - Two simulations: 1 row x 2 columns.

    Both subplots share identical x-axis and y-axis scales
    to allow direct comparison between simulations.

    Args:
        *passenger_dfs:
            One or two passenger DataFrames.

    Returns:
        list[float]:
            Gini coefficient for each simulation,
            in the same order as the input DataFrames.

    Raises:
        ValueError:
            If the number of DataFrames is not 1 or 2.
            If a DataFrame contains no valid waiting times.
            If waiting times are negative or nonfinite.

    Notes:
        Missing waiting times (NaN) are excluded.

        When every waiting time is zero, the Lorenz
        curve is defined as the equality line and
        the Gini coefficient is zero.

        The function does not modify input DataFrames.
    """

    # --------------------------------------------------------
    # Validate inputs
    # --------------------------------------------------------

    num_simulations = len(passenger_dfs)

    if num_simulations not in (1, 2):
        raise ValueError(
            "Must provide one or two passenger DataFrames"
        )

    # --------------------------------------------------------
    # Create subplot grid
    # --------------------------------------------------------

    fig, axes = plt.subplots(
        1,
        num_simulations,
        figsize=(7 * num_simulations, 6),
        sharex=True,
        sharey=True,
        squeeze=False
    )

    # Store Gini coefficients for all simulations.
    gini_coefficients = []

    # --------------------------------------------------------
    # Plot each simulation
    # --------------------------------------------------------

    for col, passenger_df in enumerate(passenger_dfs):

        ax = axes[0, col]

        # ----------------------------------------------------
        # Extract valid waiting times
        # ----------------------------------------------------

        wait_times = (
            passenger_df["wait_time"]
            .dropna()
            .to_numpy(dtype=float)
        )

        if len(wait_times) == 0:
            raise ValueError(
                f"Simulation {col + 1}: "
                "No valid waiting times available"
            )

        if not np.all(np.isfinite(wait_times)):
            raise ValueError(
                f"Simulation {col + 1}: "
                "Waiting times must be finite"
            )

        if np.any(wait_times < 0):
            raise ValueError(
                f"Simulation {col + 1}: "
                "Waiting times cannot be negative"
            )

        # ----------------------------------------------------
        # Sort waiting times
        # ----------------------------------------------------

        wait_times = np.sort(wait_times)

        n = len(wait_times)

        total_wait = wait_times.sum()

        # ----------------------------------------------------
        # Cumulative passenger fraction
        # ----------------------------------------------------

        cumulative_passengers = (
            np.arange(n + 1) / n
        )

        # ----------------------------------------------------
        # Cumulative waiting-time fraction
        # ----------------------------------------------------

        if total_wait == 0:

            # All passengers waited zero time.
            # Define this as perfect equality.
            cumulative_wait = (
                cumulative_passengers.copy()
            )

        else:

            cumulative_wait = np.concatenate(
                (
                    [0.0],
                    np.cumsum(wait_times) / total_wait
                )
            )

        # ----------------------------------------------------
        # Calculate Gini coefficient
        # ----------------------------------------------------

        area = np.trapezoid(
            cumulative_wait,
            cumulative_passengers
        )

        gini = float(
            1.0 - 2.0 * area
        )

        gini_coefficients.append(gini)

        # ----------------------------------------------------
        # Plot Lorenz curve
        # ----------------------------------------------------

        ax.plot(
            cumulative_passengers,
            cumulative_wait,
            linewidth=2,
            label=f"Lorenz Curve (Gini = {gini:.3f})"
        )

        # ----------------------------------------------------
        # Plot perfect equality line
        # ----------------------------------------------------

        ax.plot(
            [0, 1],
            [0, 1],
            linestyle="--",
            label="Perfect Equality"
        )

        # ----------------------------------------------------
        # Configure subplot
        # ----------------------------------------------------

        ax.set_title(
            f"Simulation {col + 1}: Waiting Time Lorenz Curve"
        )

        ax.set_xlabel(
            "Cumulative Fraction of Passengers"
        )

        if col == 0:
            ax.set_ylabel(
                "Cumulative Fraction of Total Waiting Time"
            )

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        ax.grid(True, alpha=0.3)
        ax.legend()

    # --------------------------------------------------------
    # Display figure
    # --------------------------------------------------------

    plt.tight_layout()
    plt.show()
