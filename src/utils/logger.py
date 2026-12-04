from pathlib import Path

def write_results(elevator_dfs, passenger_df, output_dir):

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for i, df in enumerate(elevator_dfs):

        filename = output_dir / f"elevator_{i}.csv"

        df.to_csv(filename, index=False)

    passenger_df.to_csv(
        output_dir / "passengers.csv",
        index=False
    )


def print_statistics(elevator_dfs, passenger_df):

    print("\nSimulation Statistics")
    print("---------------------")

    print("Total passengers:", len(passenger_df))

    completed = passenger_df[
        passenger_df["dropoff_time"].notna()
    ]

    print("Completed passengers:", len(completed))

    simulation_time = (
        max(len(df) for df in elevator_dfs)
        if elevator_dfs else 0
    )

    print("Simulation time:", simulation_time)

    for column in ("wait_time", "travel_time", "total_time"):

        values = completed[column].dropna()

        print(f"\n{column}:")

        if values.empty:
            print("  Minimum: None")
            print("  Maximum: None")
            print("  Average: None")
        else:
            print("  Minimum:", values.min())
            print("  Maximum:", values.max())
            print("  Average:", values.mean())
