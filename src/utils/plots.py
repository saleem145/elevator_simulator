import matplotlib.pyplot as plt


def plot_elevators(elevator_dfs): # pragma: no cover
    """
    Plot simulation results for multiple elevators.

    Creates a figure containing three vertically stacked subplots:

      1. Elevator floor versus simulation time.
      2. Onboard passenger count versus simulation time.
      3. Net change in onboard passengers versus simulation time.

    Each elevator is represented by a different color,
    consistent across all three subplots.

    Args:
        elevator_dfs: List of pandas DataFrames, one per elevator.
    """

    # Create three vertically stacked subplots sharing
    # the same simulation time axis.
    fig, axes = plt.subplots(
        3, 1,
        figsize=(14, 12),
        sharex=True
    )

    # Use a color palette with ten distinct colors.
    colors = plt.get_cmap("tab10")

    # --------------------------------------------------------
    # Plot each elevator
    # --------------------------------------------------------

    for i, elevator_df in enumerate(elevator_dfs):

        # Assign a consistent color to each elevator.
        color = colors(i % 10)

        # Calculate net change in onboard passengers.
        change = (
            elevator_df["boarded_count"]
            - elevator_df["dropped_off_count"]
        )

        # Plot 1: Elevator floor versus time.
        axes[0].plot(
            elevator_df["time"],
            elevator_df["floor"],
            color=color,
            label=f"Elevator {i}"
        )

        # Plot 2: Onboard passenger count versus time.
        axes[1].plot(
            elevator_df["time"],
            elevator_df["onboard_count"],
            color=color,
            label=f"Elevator {i}"
        )

        # Plot 3: Net change in onboard passengers.
        axes[2].plot(
            elevator_df["time"],
            change,
            color=color,
            label=f"Elevator {i}"
        )

    # --------------------------------------------------------
    # Configure subplot labels and titles
    # --------------------------------------------------------

    axes[0].set_ylabel("Floor")
    axes[0].set_title("Elevator Floor vs Time")

    axes[1].set_ylabel("Onboard Count")
    axes[1].set_title("Onboard Passengers vs Time")

    axes[2].set_xlabel("Simulation Time")
    axes[2].set_ylabel("Change in Passengers")
    axes[2].set_title("Net Change in Onboard Passengers vs Time")

    # Add grid lines to all three subplots.
    for ax in axes:
        ax.grid(True)

    # Display the elevator legend on the first subplot.
    axes[0].legend()

    # Adjust spacing between subplots.
    plt.tight_layout()

    # Display the figure.
    plt.show()


def plot_passengers(passenger_df, bins=30): # pragma: no cover
    """
    Plot histograms of passenger timing statistics.

    Creates three vertically stacked histograms:

      1. Passenger waiting time.
      2. Passenger travel time.
      3. Passenger total time.

    Args:
        passenger_df: DataFrame containing passenger statistics.
        bins: Number of histogram bins (default 30).

    Missing values are excluded from the histograms.
    """

    # Timing columns and corresponding plot titles.
    columns = [
        ("wait_time", "Passenger Waiting Time"),
        ("travel_time", "Passenger Travel Time"),
        ("total_time", "Passenger Total Time")
    ]

    # Create three vertically stacked subplots.
    fig, axes = plt.subplots(
        3, 1,
        figsize=(12, 12)
    )

    # --------------------------------------------------------
    # Generate histograms
    # --------------------------------------------------------

    for ax, (column, title) in zip(axes, columns):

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
            ax.axvline(
                values.mean(),
                color="red",
                linestyle="--",
                linewidth=2,
                label=f"Mean: {values.mean():.2f}"
            )
            ax.legend()

        # Configure labels and title.
        ax.set_xlabel("Time (Simulation Steps)")
        ax.set_ylabel("Number of Passengers")
        ax.set_title(title)
        ax.grid(True, alpha=0.3)

    # Adjust spacing between subplots.
    plt.tight_layout()
    plt.show()


def plot_travel_distance_vs_time(passenger_df): # pragma: no cover
    """
    Plot passenger travel distance versus travel time.

    Travel distance is measured in floors:
        abs(destination - source)

    Each point represents one completed passenger trip.
    """

    # Calculate the number of floors travelled.
    distance = (
        passenger_df["destination"] - passenger_df["source"]
    ).abs()

    # Get travel times.
    travel_time = passenger_df["travel_time"]

    # Create scatter plot.
    plt.figure(figsize=(12, 6))

    plt.scatter(
        distance,
        travel_time,
        s=15,
        alpha=0.5
    )

    plt.xlabel("Travel Distance (Floors)")
    plt.ylabel("Travel Time (Simulation Steps)")
    plt.title("Passenger Travel Distance vs Travel Time")

    plt.grid(True)
    plt.tight_layout()
    plt.show()