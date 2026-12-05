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
    seed=None,
    floor_probability=None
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

    Floor selection follows these rules:

      1. If floor_probability is None, all floors are selected
         uniformly using the original generation algorithm.

      2. Otherwise, floor 0 has probability floor_probability.

      3. The remaining probability is distributed uniformly
         across floors 1 through num_floors - 1.

      4. Source and destination must be different.

    Source and destination are sampled from the same floor
    distribution, with destination sampling conditioned on
    destination != source.

    Backward compatibility:
        When floor_probability is None, the original random
        number generation sequence is preserved exactly.

        For the same seed, num_passengers, num_floors, and
        duration, this produces the same requests as the
        original implementation.

    Args:
        num_passengers:
            Number of passenger requests to generate.

        num_floors:
            Number of floors in the building.

        duration:
            Number of simulation time steps during which
            requests may arrive.

        seed:
            Optional random seed for reproducible results.

        floor_probability:
            Optional probability of selecting floor 0.

            Valid range:
                0 <= floor_probability < 1

            None means all floors are equally likely.

    Returns:
        A list of dictionaries representing passenger requests,
        sorted by request time.

    Raises:
        ValueError:
            If num_passengers is negative, num_floors is less
            than two, duration is not positive, or the floor
            probability is invalid.

            Also raises ValueError when num_floors == 2,
            floor_probability == 0, and num_passengers > 0,
            because no valid source/destination pair can
            be generated.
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
    # Validate floor probability
    # ----------------------------------------------------

    # None indicates the original uniform distribution.
    #
    # When specified, the probability must satisfy:
    #
    #     0 <= floor_probability < 1
    #
    # A probability of 1 would make every floor selection
    # return floor 0, preventing a different destination.
    if floor_probability is not None:

        if not 0 <= floor_probability < 1:
            raise ValueError(
                "floor_probability must be between "
                "0 (inclusive) and 1 (exclusive)"
            )

        # When only two floors exist and floor_probability
        # is zero, floor 1 is always selected.
        #
        # Therefore, no two distinct floors can be generated.
        #
        # Reject this configuration when passenger requests
        # actually need to be generated.
        if (
            num_floors == 2
            and floor_probability == 0
            and num_passengers > 0
        ):
            raise ValueError(
                "floor_probability=0 requires at least "
                "three floors"
            )

    # ----------------------------------------------------
    # Initialize random number generator
    # ----------------------------------------------------

    # Use a dedicated random number generator rather than
    # modifying Python's global random state.
    #
    # Providing a seed makes the generated request sequence
    # reproducible, which is useful when comparing scheduling
    # algorithms and elevator direction heuristics.
    rng = random.Random(seed)

    # ----------------------------------------------------
    # Weighted floor selection helper
    # ----------------------------------------------------

    def select_floor():
        """
        Select a floor according to floor_probability.

        Floor 0 receives probability floor_probability.

        The remaining probability is distributed uniformly
        across floors 1 through num_floors - 1.

        This helper is used only when floor_probability
        is explicitly specified.

        The original uniform generation path does not
        call this helper, preserving backward compatibility.
        """

        # Select floor 0 with the specified probability.
        if rng.random() < floor_probability:
            return 0

        # Otherwise, select uniformly among the remaining
        # floors, excluding floor zero.
        return rng.randrange(1, num_floors)

    # ----------------------------------------------------
    # Generate passenger requests
    # ----------------------------------------------------

    requests = []

    for i in range(num_passengers):

        # ------------------------------------------------
        # Select request time
        # ------------------------------------------------

        # randrange(duration) returns an integer between
        # 0 and duration - 1, inclusive.
        request_time = rng.randrange(duration)

        # ------------------------------------------------
        # Select source and destination floors
        # ------------------------------------------------

        if floor_probability is None:

            # --------------------------------------------
            # Original uniform generation algorithm
            # --------------------------------------------

            # IMPORTANT:
            #
            # This block is intentionally identical to
            # the original implementation.
            #
            # It consumes the same random draws in the
            # same order, ensuring that the same seed
            # produces the same passenger requests.

            # Select a random source floor.
            source = rng.randrange(num_floors)

            # Select a destination from num_floors - 1
            # possible values.
            destination = rng.randrange(num_floors - 1)

            # Skip the source floor in the destination mapping.
            #
            # This guarantees destination != source
            # without rejection sampling.
            if destination >= source:
                destination += 1

        else:

            # --------------------------------------------
            # Weighted floor generation algorithm
            # --------------------------------------------

            # Select the source floor using the configured
            # floor probability distribution.
            source = select_floor()

            # Select a destination using the same distribution.
            destination = select_floor()

            # Reject destinations equal to the source.
            #
            # Rejection sampling produces the configured
            # distribution conditional on destination
            # being different from source.
            #
            # Parameter validation above ensures that
            # at least two floors have positive probability,
            # preventing an infinite loop.
            while destination == source:
                destination = select_floor()

        # ------------------------------------------------
        # Construct passenger request
        # ------------------------------------------------

        # Passenger IDs are sequential and unique.
        requests.append({
            "time": request_time,
            "id": f"passenger{i + 1}",
            "source": source,
            "dest": destination
        })

    # ----------------------------------------------------
    # Sort requests chronologically
    # ----------------------------------------------------

    # Python's sort is stable.
    #
    # Passengers with identical request times retain
    # their original generation order.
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
        filename:
            Path to the output CSV file.

        requests:
            List of passenger request dictionaries.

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

    The command-line interface allows configuration of:
      - Number of passengers.
      - Number of floors.
      - Request arrival duration.
      - Random seed.
      - Optional probability of selecting floor 0.
      - Output filename.
    """

    # ----------------------------------------------------
    # Create argument parser
    # ----------------------------------------------------

    parser = argparse.ArgumentParser(
        description="Generate random elevator requests"
    )

    # ----------------------------------------------------
    # Number of passengers
    # ----------------------------------------------------

    parser.add_argument(
        "--passengers",
        type=int,
        default=100
    )

    # ----------------------------------------------------
    # Number of floors
    # ----------------------------------------------------

    # Floors are indexed from 0 to num_floors - 1.
    parser.add_argument(
        "--floors",
        type=int,
        default=20
    )

    # ----------------------------------------------------
    # Request arrival duration
    # ----------------------------------------------------

    # Requests may arrive at times 0 through duration - 1.
    parser.add_argument(
        "--duration",
        type=int,
        default=100
    )

    # ----------------------------------------------------
    # Random seed
    # ----------------------------------------------------

    # Providing a seed makes generation reproducible.
    parser.add_argument(
        "--seed",
        type=int,
        default=None
    )

    # ----------------------------------------------------
    # Floor probability
    # ----------------------------------------------------

    # Optional probability of selecting floor zero.
    #
    # When omitted, the original uniform generation
    # algorithm is used.
    #
    # Example:
    #
    #   --floor_probability 0.7
    #
    # Gives floor zero a 70% probability during each
    # unconditioned floor-selection draw.
    #
    # Valid range:
    #   0 <= floor_probability < 1
    parser.add_argument(
        "--floor_probability",
        type=float,
        default=None,
        help=(
            "Probability of selecting floor 0 "
            "(0 <= p < 1). "
            "Default: uniform floor selection."
        )
    )

    # ----------------------------------------------------
    # Output filename
    # ----------------------------------------------------

    parser.add_argument(
        "--output",
        default="requests.csv"
    )

    # Parse command-line arguments.
    args = parser.parse_args()

    # ----------------------------------------------------
    # Generate passenger requests
    # ----------------------------------------------------

    requests = generate_requests(
        num_passengers=args.passengers,
        num_floors=args.floors,
        duration=args.duration,
        seed=args.seed,
        floor_probability=args.floor_probability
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

# Execute main() only when this module is run directly
# or invoked using Python's -m option.
#
# Importing generate_requests() from another module
# will not execute the command-line interface.
if __name__ == "__main__":
    main()
