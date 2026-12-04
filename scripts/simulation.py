import argparse

from src.utils.requests import load_requests
from src.utils.logger import write_results, print_statistics
from src.system import System

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--input", required=True)
    parser.add_argument("--elevators", type=int, default=3)
    parser.add_argument("--floors", type=int, default=52)
    parser.add_argument("--capacity", type=int, default=4)

    parser.add_argument(
        "--heuristic",
        type=str,
        default="nearest_request_heuristic"
    )

    parser.add_argument(
        "--scheduler",
        type=str,
        default="round_robin_scheduler"
    )

    parser.add_argument(
        "--output",
        default="data/results",
        help="Directory for simulation output files"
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

    elevator_dfs, passenger_df = system.run(requests)

    write_results(
        elevator_dfs,
        passenger_df,
        args.output
    )

    print_statistics(
        elevator_dfs,
        passenger_df
    )


if __name__ == "__main__":
    main()