from .base_scheduler import BaseScheduler

class EstimatedWaitTimeScheduler(BaseScheduler):
    """
    Assign passengers to the elevator with the smallest
    estimated pickup waiting time.

    The scheduler considers:
      - Current elevator floor.
      - Current direction of travel.
      - Passenger pickup floor and direction.
      - Existing onboard destinations.
      - Existing assigned pickup floors.
      - Available elevator capacity.

    Estimates assume one simulation step per floor.

    This is an approximate scheduler. It does not model
    every intermediate stop or future passenger request.
    """

    def __init__(self, elevators):
        """
        Initialize the scheduler with the elevator collection.

        Args:
            elevators: List of Elevator objects.
        """

        super().__init__(elevators)

    # --------------------------------------------------------
    # Determine the end of an elevator's current sweep
    # --------------------------------------------------------

    def get_sweep_endpoint(self, elevator):
        """
        Estimate the furthest floor the elevator needs
        to reach before reversing direction.

        For an upward-moving elevator, this is the
        highest relevant pickup or destination floor.

        For a downward-moving elevator, this is the
        lowest relevant pickup or destination floor.

        Returns:
            Estimated endpoint of the current sweep.
        """

        floor = elevator.current_floor

        # Collect pickup floors and onboard destinations.
        floors = (
            elevator.waiting_up.floors()
            + elevator.waiting_down.floors()
            + elevator.travelling_up.floors()
            + elevator.travelling_down.floors()
        )

        if elevator.direction == elevator.UP:
            ahead = [f for f in floors if f > floor]
            return max(ahead, default=floor)

        if elevator.direction == elevator.DOWN:
            ahead = [f for f in floors if f < floor]
            return min(ahead, default=floor)

        return floor

    # --------------------------------------------------------
    # Estimate pickup waiting time
    # --------------------------------------------------------

    def estimate_wait_time(self, elevator, passenger):
        """
        Estimate the number of simulation steps required
        for an elevator to reach a passenger.

        An elevator moving toward a pickup floor in the
        passenger's desired direction is preferred.

        Otherwise, estimate the time required to finish
        the current sweep and return toward the passenger.

        This estimate ignores intermediate boarding and
        dropoff delays.
        """

        current = elevator.current_floor
        pickup = passenger.source

        direction = elevator.direction
        requested_direction = passenger.direction

        # ----------------------------------------------------
        # Case 1: Elevator is idle
        # ----------------------------------------------------

        if direction == elevator.IDLE:
            return abs(pickup - current)

        # ----------------------------------------------------
        # Case 2: Elevator moving UP
        # ----------------------------------------------------

        if direction == elevator.UP:

            # Elevator is below the passenger and both
            # are travelling upward.
            if (
                pickup >= current
                and requested_direction == elevator.UP
            ):
                return pickup - current

            # Otherwise, estimate finishing the upward
            # sweep before returning to the pickup floor.
            endpoint = self.get_sweep_endpoint(elevator)

            return (
                abs(endpoint - current)
                + abs(endpoint - pickup)
            )

        # ----------------------------------------------------
        # Case 3: Elevator moving DOWN
        # ----------------------------------------------------

        if direction == elevator.DOWN:

            # Elevator is above the passenger and both
            # are travelling downward.
            if (
                pickup <= current
                and requested_direction == elevator.DOWN
            ):
                return current - pickup

            # Otherwise, estimate finishing the downward
            # sweep before returning to the pickup floor.
            endpoint = self.get_sweep_endpoint(elevator)

            return (
                abs(endpoint - current)
                + abs(endpoint - pickup)
            )

        raise ValueError("Invalid elevator direction")

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the elevator with the smallest estimated
        pickup waiting time.

        Ties are resolved by choosing the first elevator
        in the collection.

        Returns:
            Selected Elevator object.
        """

        if not self.elevators:
            raise ValueError("No elevators available")

        return min(
            self.elevators,
            key=lambda elevator: (
                self.estimate_wait_time(elevator, passenger)
            )
        )
