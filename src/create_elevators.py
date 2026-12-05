from .elevator import Elevator


def create_identical_elevators(
    num_elevators,
    num_floors,
    capacity,
    heuristic
):
    """
    Create a list of identical elevators.

    All elevators have:
      - The same passenger capacity.
      - The same set of served floors.
      - The same direction-selection heuristic.

    Each elevator serves every floor in the building,
    from floor 0 through num_floors - 1.

    Their initial floors are distributed approximately
    evenly throughout the building.

    Args:
        num_elevators:
            Number of elevators to create.

        num_floors:
            Total number of floors in the building.

        capacity:
            Maximum passenger capacity per elevator.

        heuristic:
            Name of the direction-selection heuristic.

    Returns:
        List of instantiated Elevator objects.

    Raises:
        ValueError:
            If num_elevators, num_floors, or capacity
            is not positive.

    Example:
        Four elevators in a 52-floor building start at:

            [0, 17, 34, 51]

        All four elevators serve floors 0 through 51.
    """

    # --------------------------------------------------------
    # Validate configuration
    # --------------------------------------------------------

    if num_elevators <= 0:
        raise ValueError(
            "Number of elevators must be positive"
        )

    if num_floors <= 0:
        raise ValueError(
            "Number of floors must be positive"
        )

    if capacity <= 0:
        raise ValueError(
            "Capacity must be positive"
        )

    # --------------------------------------------------------
    # Determine served floors
    # --------------------------------------------------------

    # Identical elevators serve every floor in the building.
    #
    # The Elevator constructor converts this collection
    # into a frozenset for internal storage.
    served_floors = range(num_floors)

    # --------------------------------------------------------
    # Construct elevators
    # --------------------------------------------------------

    # Distribute initial elevator positions evenly
    # between the lowest and highest building floors.
    #
    # For multiple elevators:
    #
    #   initial_floor =
    #       i * (num_floors - 1) // (num_elevators - 1)
    #
    # Integer division rounds down intermediate positions.
    #
    # For a single elevator, start at floor zero to avoid
    # division by zero.
    elevators = [
        Elevator(
            elevator_id=i,
            capacity=capacity,
            served_floors=served_floors,
            heuristic=heuristic,
            initial_floor=(
                i * (num_floors - 1) // (num_elevators - 1)
                if num_elevators > 1
                else 0
            )
        )
        for i in range(num_elevators)
    ]

    return elevators



def create_zoned_elevators(
    zones,
    capacity,
    heuristic
):
    """
    Create a list of elevators with individually specified
    floor service ranges and initial positions.

    Each element of zones is a tuple containing:

        (start_floor, end_floor, initial_floor)

    Each tuple defines one elevator.

    All elevators have:
      - The same passenger capacity.
      - The same direction-selection heuristic.

    Each elevator may have:
      - A different range of served floors.
      - A different initial floor.

    Floor ranges are inclusive.

    Args:
        zones:
            List of tuples specifying elevator configurations.

            Each tuple contains:
              - start_floor: Lowest served floor.
              - end_floor: Highest served floor.
              - initial_floor: Initial elevator position.

            initial_floor may be None, in which case
            Elevator initializes it to start_floor.

        capacity:
            Maximum passenger capacity per elevator.

        heuristic:
            Name of the direction-selection heuristic.

    Returns:
        List of instantiated Elevator objects.

    Raises:
        ValueError:
            If zones is empty, capacity is invalid,
            floor values are invalid, or start_floor
            exceeds end_floor.

    Example:
        zones = [
            (0, 17, 0),
            (0, 17, 10),
            (18, 34, 18),
            (35, 51, 35)
        ]

        Creates four elevators serving different zones.
    """

    # --------------------------------------------------------
    # Validate configuration
    # --------------------------------------------------------

    # Require at least one elevator configuration.
    if not zones:
        raise ValueError(
            "At least one elevator zone is required"
        )

    # Every elevator must have positive capacity.
    if capacity <= 0:
        raise ValueError(
            "Capacity must be positive"
        )

    # --------------------------------------------------------
    # Construct elevators
    # --------------------------------------------------------

    elevators = []

    # Each zone tuple corresponds to one elevator.
    for i, zone in enumerate(zones):

        # Unpack the zone configuration.
        start_floor, end_floor, initial_floor = zone

        # ----------------------------------------------------
        # Validate floor range
        # ----------------------------------------------------

        # Floor numbers must be nonnegative integers.
        if (
            type(start_floor) is not int
            or type(end_floor) is not int
            or start_floor < 0
            or end_floor < 0
        ):
            raise ValueError(
                "Invalid zone floor"
            )

        # The starting floor must not exceed the ending floor.
        if start_floor > end_floor:
            raise ValueError(
                "Zone start floor exceeds end floor"
            )

        # ----------------------------------------------------
        # Determine served floors
        # ----------------------------------------------------

        # Both endpoints are included in the service range.
        #
        # Example:
        #   start_floor = 10
        #   end_floor = 20
        #
        # Produces floors 10 through 20 inclusive.
        served_floors = range(
            start_floor,
            end_floor + 1
        )

        # ----------------------------------------------------
        # Construct elevator
        # ----------------------------------------------------

        # Elevator validates initial_floor and defaults
        # to min(served_floors) when it is None.
        elevator = Elevator(
            elevator_id=i,
            capacity=capacity,
            served_floors=served_floors,
            heuristic=heuristic,
            initial_floor=initial_floor
        )

        elevators.append(elevator)

    return elevators
