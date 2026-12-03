import argparse
import csv

from src.passenger import Passenger
from src.system import System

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


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--input", required=True)
    parser.add_argument("--elevators", type=int, default=3)
    parser.add_argument("--floors", type=int, default=52)
    parser.add_argument("--capacity", type=int, default=4)
    parser.add_argument("--heuristic", type=str, default="nearest_request_heuristic")
    parser.add_argument("--scheduler", type=str, default="round_robin_scheduler")
    parser.add_argument(
        "--output",
        default="elevator_positions.csv"
    )

    args = parser.parse_args()

    requests = load_requests(args.input)

    system = System(
        capacity=args.capacity,
        num_floors=args.floors,
        num_elevators=args.elevators,
        heuristic=args.heuristic,
        scheduler=args.scheduler
    )

    system.run(requests)

    system.write_positions(args.output)
    system.print_statistics()


if __name__ == "__main__":
    main()
