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
