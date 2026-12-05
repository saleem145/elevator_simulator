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
      - The same number of building floors.
      - The same direction-selection heuristic.

    Their initial floors are distributed approximately
    evenly throughout the building.

    Args:
        num_elevators: Number of elevators to create.
        num_floors: Total number of floors in the building.
        capacity: Maximum passenger capacity per elevator.
        heuristic: Name of the direction heuristic.

    Returns:
        List of instantiated Elevator objects.
    """

    # Validate configuration.
    if num_elevators <= 0:
        raise ValueError("Number of elevators must be positive")

    if num_floors <= 0:
        raise ValueError("Number of floors must be positive")

    if capacity <= 0:
        raise ValueError("Capacity must be positive")

    # Construct elevators with evenly spaced initial floors.
    elevators = [
        Elevator(
            elevator_id=i,
            capacity=capacity,
            num_floors=num_floors,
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
