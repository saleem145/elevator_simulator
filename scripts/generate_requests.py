
import argparse
import csv
import random


# --------------------------------------------------------
# Generate passenger requests
# --------------------------------------------------------

def generate_requests(
    num_passengers,
    num_floors,
    duration,
    seed=None
):
    """
    Generate random passenger requests for an elevator simulation.

    Each request contains:
      - time: Simulation time when the passenger requests service.
      - id: Unique passenger identifier.
      - source: Floor where the passenger requests pickup.
      - dest: Destination floor.

    Request times are uniformly distributed over the simulation
    interval [0, duration - 1].

    Source and destination floors are uniformly selected from
    [0, num_floors - 1], with the constraint that they differ.

    Args:
        num_passengers: Number of passenger requests to generate.
        num_floors: Number of floors in the building.
        duration: Number of time steps during which requests
                  may arrive.
        seed: Optional random seed for reproducible results.

    Returns:
        A list of dictionaries representing passenger requests,
        sorted by request time.

    Raises:
        ValueError: If num_passengers is negative,
                    num_floors is less than two,
                    or duration is not positive.
    """

    # ----------------------------------------------------
    # Validate generation parameters
    # ----------------------------------------------------

    if num_passengers < 0:
        raise ValueError(
            "Number of passengers cannot be negative"
        )

    if num_floors < 2:
        raise ValueError(
            "At least two floors are required"
        )

    if duration <= 0:
        raise ValueError(
            "Duration must be positive"
        )

    # ----------------------------------------------------
    # Initialize random number generator
    # ----------------------------------------------------

    # Use a dedicated random number generator rather than
    # the global random state.
    #
    # Providing a seed produces the same sequence of requests
    # across repeated runs, which is useful when comparing
    # elevator scheduling algorithms and direction heuristics.
    #
    # If seed is None, the generator uses system randomness.
    rng = random.Random(seed)

    requests = []

    # ----------------------------------------------------
    # Generate passenger requests
    # ----------------------------------------------------

    for i in range(num_passengers):

        # Select a random request time.
        #
        # randrange(duration) generates an integer between
        # 0 and duration - 1, inclusive.
        request_time = rng.randrange(duration)

        # Select a random pickup floor.
        #
        # Floors are zero-based:
        #   0, 1, ..., num_floors - 1
        source = rng.randrange(num_floors)

        # Select a destination floor different from source.
        #
        # First select an integer from a range containing
        # num_floors - 1 possible values.
        destination = rng.randrange(num_floors - 1)

        # Skip the source floor in the destination mapping.
        #
        # For example, with 5 floors and source = 2:
        #
        #   Generated value    Destination
        #         0                 0
        #         1                 1
        #         2                 3
        #         3                 4
        #
        # This guarantees destination != source without
        # requiring repeated random draws.
        if destination >= source:
            destination += 1

        # Create a passenger request.
        #
        # Passenger IDs are generated sequentially and are
        # unique within this request set.
        requests.append({
            "time": request_time,
            "id": f"passenger{i + 1}",
            "source": source,
            "dest": destination
        })

    # ----------------------------------------------------
    # Sort requests chronologically
    # ----------------------------------------------------

    # Sort requests by arrival time.
    #
    # Python's sort is stable, so passengers with identical
    # request times retain their original generation order.
    requests.sort(
        key=lambda r: r["time"]
    )

    return requests


# --------------------------------------------------------
# Write requests to CSV
# --------------------------------------------------------

def write_requests(filename, requests):
    """
    Write generated passenger requests to a CSV file.

    Args:
        filename: Path to the output CSV file.
        requests: List of passenger request dictionaries.

    CSV columns:
        time, id, source, dest

    The CSV file can be loaded by the simulation's
    load_requests() function.
    """

    # Open the output file for writing.
    #
    # newline="" prevents extra blank lines when using
    # the csv module on certain operating systems.
    with open(filename, "w", newline="") as file:

        # Create a CSV writer using the expected column order.
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "time",
                "id",
                "source",
                "dest"
            ]
        )

        # Write the column headers.
        writer.writeheader()

        # Write all passenger requests.
        writer.writerows(requests)


# --------------------------------------------------------
# Command-line interface
# --------------------------------------------------------

def main():
    """
    Parse command-line arguments and generate a CSV file
    containing random passenger requests.

    The command-line interface allows the user to configure:
      - Number of passengers.
      - Number of floors.
      - Request arrival duration.
      - Random seed.
      - Output filename.
    """

    # Create the command-line argument parser.
    parser = argparse.ArgumentParser(
        description="Generate random elevator requests"
    )

    # Number of passenger requests to generate.
    parser.add_argument(
        "--passengers",
        type=int,
        default=100
    )

    # Number of floors in the simulated building.
    parser.add_argument(
        "--floors",
        type=int,
        default=20
    )

    # Number of time steps over which requests arrive.
    #
    # Requests may occur at times 0 through duration - 1.
    parser.add_argument(
        "--duration",
        type=int,
        default=100
    )

    # Optional random seed.
    #
    # Using the same seed and generation parameters
    # produces identical passenger requests.
    parser.add_argument(
        "--seed",
        type=int,
        default=None
    )

    # Output CSV filename.
    parser.add_argument(
        "--output",
        default="requests.csv"
    )

    # Parse the supplied command-line arguments.
    args = parser.parse_args()

    # ----------------------------------------------------
    # Generate requests
    # ----------------------------------------------------

    requests = generate_requests(
        num_passengers=args.passengers,
        num_floors=args.floors,
        duration=args.duration,
        seed=args.seed
    )

    # ----------------------------------------------------
    # Write requests to CSV
    # ----------------------------------------------------

    write_requests(
        args.output,
        requests
    )

    # Report the number of generated requests
    # and the output file location.
    print(
        f"Generated {len(requests)} requests "
        f"in {args.output}"
    )


# --------------------------------------------------------
# Script entry point
# --------------------------------------------------------

# Execute main() only when this file is run as a script.
#
# Importing generate_requests() from another module
# will not execute the command-line interface.
if __name__ == "__main__":
    main()
