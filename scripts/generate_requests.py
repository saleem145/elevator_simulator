
import argparse
import csv
import random


def generate_requests(
    num_passengers,
    num_floors,
    duration,
    seed=None
):
    """Generate random elevator passenger requests."""

    if num_passengers < 0:
        raise ValueError("Number of passengers cannot be negative")

    if num_floors < 2:
        raise ValueError("At least two floors are required")

    if duration <= 0:
        raise ValueError("Duration must be positive")

    rng = random.Random(seed)

    requests = []

    for i in range(num_passengers):

        request_time = rng.randrange(duration)

        source = rng.randrange(num_floors)

        destination = rng.randrange(num_floors - 1)

        # Ensure destination differs from source.
        if destination >= source:
            destination += 1

        requests.append({
            "time": request_time,
            "id": f"passenger{i + 1}",
            "source": source,
            "dest": destination
        })

    requests.sort(key=lambda r: r["time"])

    return requests


def write_requests(filename, requests):
    """Write passenger requests to a CSV file."""

    with open(filename, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=["time", "id", "source", "dest"]
        )

        writer.writeheader()
        writer.writerows(requests)


def main():

    parser = argparse.ArgumentParser(
        description="Generate random elevator requests"
    )

    parser.add_argument(
        "--passengers", type=int, default=100
    )

    parser.add_argument(
        "--floors", type=int, default=20
    )

    parser.add_argument(
        "--duration", type=int, default=100
    )

    parser.add_argument(
        "--seed", type=int, default=None
    )

    parser.add_argument(
        "--output", default="requests.csv"
    )

    args = parser.parse_args()

    requests = generate_requests(
        num_passengers=args.passengers,
        num_floors=args.floors,
        duration=args.duration,
        seed=args.seed
    )

    write_requests(args.output, requests)

    print(
        f"Generated {len(requests)} requests "
        f"in {args.output}"
    )


if __name__ == "__main__":
    main()
