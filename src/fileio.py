import csv
from pathlib import Path

from .passenger import Passenger

def load_requests(filename):

    passengers = []

    with open(filename, newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            passenger = Passenger(
                passenger_id=row["id"],
                source=int(row["source"]),
                destination=int(row["dest"]),
                request_time=int(row["time"])
            )

            passengers.append(passenger)

    return passengers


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
