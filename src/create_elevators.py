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
    initial_floors,
    capacity,
    heuristic
):
    """
    Create elevators with individually specified service zones
    and initial positions.

    Each zone is a tuple:

        (start_floor, end_floor)

    The corresponding initial position is provided separately
    through initial_floors.

    Floor ranges are inclusive.

    Args:
        zones:
            List of (start_floor, end_floor) tuples.

        initial_floors:
            List of initial elevator positions.

            Each element corresponds to the zone at the
            same index.

            None indicates that the elevator should start
            at its lowest served floor.

        capacity:
            Maximum passenger capacity per elevator.

        heuristic:
            Name of the direction-selection heuristic.

    Returns:
        List of instantiated Elevator objects.

    Raises:
        ValueError:
            If zones is empty, list lengths differ,
            capacity is invalid, or zone boundaries
            are invalid.

        ValueError:
            Propagated from Elevator if an initial floor
            or heuristic is invalid.
    """

    # --------------------------------------------------------
    # Validate configuration
    # --------------------------------------------------------

    if not zones:
        raise ValueError(
            "At least one elevator zone is required"
        )

    # Each zone must have a corresponding initial floor.
    if len(zones) != len(initial_floors):
        raise ValueError(
            "Number of zones and initial floors must match"
        )

    if capacity <= 0:
        raise ValueError(
            "Capacity must be positive"
        )

    # --------------------------------------------------------
    # Construct elevators
    # --------------------------------------------------------

    elevators = []

    # Pair each zone with its corresponding initial floor.
    for i, (zone, initial_floor) in enumerate(
        zip(zones, initial_floors)
    ):

        start_floor, end_floor = zone

        # ----------------------------------------------------
        # Validate zone boundaries
        # ----------------------------------------------------

        if (
            type(start_floor) is not int
            or type(end_floor) is not int
            or start_floor < 0
            or end_floor < 0
        ):
            raise ValueError(
                "Invalid zone floor"
            )

        if start_floor > end_floor:
            raise ValueError(
                "Zone start floor exceeds end floor"
            )

        # ----------------------------------------------------
        # Determine served floors
        # ----------------------------------------------------

        # Both endpoints are included.
        served_floors = range(
            start_floor,
            end_floor + 1
        )

        # ----------------------------------------------------
        # Construct elevator
        # ----------------------------------------------------

        # Elevator validates initial_floor.
        #
        # If initial_floor is None, Elevator initializes
        # its position to min(served_floors).
        elevator = Elevator(
            elevator_id=i,
            capacity=capacity,
            served_floors=served_floors,
            heuristic=heuristic,
            initial_floor=initial_floor
        )

        elevators.append(elevator)

    return elevators


def create_express_elevators(
    stops,
    initial_floors,
    capacity,
    heuristic
):
    """
    Create a list of express elevators with individually
    specified stopping floors and initial positions.

    Each element of stops is a set containing the floors
    where the corresponding elevator is permitted to stop.

    Unlike zoned elevators, express elevators may serve
    noncontiguous floors.

    All elevators have:
      - The same passenger capacity.
      - The same direction-selection heuristic.

    Each elevator may have:
      - A different set of served floors.
      - A different initial floor.

    Args:
        stops:
            List of sets specifying the floors served
            by each elevator.

        initial_floors:
            List of initial elevator positions.

            Each element corresponds to the elevator
            at the same index in stops.

            None indicates that the elevator should start
            at its lowest served floor.

        capacity:
            Maximum passenger capacity per elevator.

        heuristic:
            Name of the direction-selection heuristic.

    Returns:
        List of instantiated Elevator objects.

    Raises:
        ValueError:
            If stops is empty, the number of initial floors
            does not match the number of stop configurations,
            or capacity is invalid.

            Elevator also raises ValueError for invalid
            served floors, initial floors, or heuristic.
    """

    # --------------------------------------------------------
    # Validate configuration
    # --------------------------------------------------------

    # Require at least one elevator configuration.
    if not stops:
        raise ValueError(
            "At least one elevator stop configuration is required"
        )

    # Each elevator must have a corresponding initial floor.
    if len(stops) != len(initial_floors):
        raise ValueError(
            "Number of stops and initial floors must match"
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

    # Each set of stops corresponds to one elevator.
    for i, (served_floors, initial_floor) in enumerate(
        zip(stops, initial_floors)
    ):

        # ----------------------------------------------------
        # Determine served floors
        # ----------------------------------------------------

        # Convert the stopping floors to an immutable set.
        #
        # This prevents accidental modification of the
        # elevator's service configuration.
        #
        # Elevator validates that the set is nonempty
        # and contains valid nonnegative integer floors.
        served_floors = frozenset(served_floors)

        # ----------------------------------------------------
        # Construct elevator
        # ----------------------------------------------------

        # Elevator validates initial_floor and defaults
        # to min(served_floors) when it is None.
        #
        # Express elevators may pass through unserved
        # floors without stopping.
        elevator = Elevator(
            elevator_id=i,
            capacity=capacity,
            served_floors=served_floors,
            heuristic=heuristic,
            initial_floor=initial_floor
        )

        elevators.append(elevator)

    return elevators
