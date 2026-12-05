from .base_scheduler import BaseScheduler


class EstimatedWaitTimeScheduler(BaseScheduler):
    """
    Assign passengers to the eligible elevator with the
    smallest estimated pickup waiting time.

    The scheduler considers:
      - Current elevator floor.
      - Current direction of travel.
      - Passenger pickup floor and direction.
      - Existing onboard destinations.
      - Existing assigned pickup floors.
      - Available elevator capacity (not yet explicitly
        incorporated into the waiting-time estimate).

    Only elevators capable of serving both the passenger's
    source and destination floors are considered.

    The System class determines elevator eligibility
    through its eligible_elevators() method.

    Estimates assume one simulation step per floor.

    This is an approximate scheduler. It does not model
    every intermediate stop or future passenger request.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, system):
        """
        Initialize the scheduler with the System instance.

        Args:
            system:
                System instance managing the elevators.

        The scheduler retains a reference to System,
        allowing it to:
          - Retrieve eligible elevators.
          - Inspect elevator positions and directions.
          - Estimate pickup waiting times.

        The scheduler does not modify System directly.
        """

        super().__init__(system)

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

        Args:
            elevator:
                Elevator whose current sweep is evaluated.

        Returns:
            Estimated endpoint of the current sweep.

        If no requests exist ahead, the current floor
        is returned.
        """

        # Current elevator position.
        floor = elevator.current_floor

        # Collect all floors associated with:
        #   - Waiting upward passengers.
        #   - Waiting downward passengers.
        #   - Onboard upward passengers.
        #   - Onboard downward passengers.
        floors = (
            elevator.waiting_up.floors()
            + elevator.waiting_down.floors()
            + elevator.travelling_up.floors()
            + elevator.travelling_down.floors()
        )

        # ----------------------------------------------------
        # Elevator moving UP
        # ----------------------------------------------------

        if elevator.direction == elevator.UP:

            # Only floors above the current position
            # contribute to the remaining upward sweep.
            ahead = [
                f for f in floors
                if f > floor
            ]

            return max(
                ahead,
                default=floor
            )

        # ----------------------------------------------------
        # Elevator moving DOWN
        # ----------------------------------------------------

        if elevator.direction == elevator.DOWN:

            # Only floors below the current position
            # contribute to the remaining downward sweep.
            ahead = [
                f for f in floors
                if f < floor
            ]

            return min(
                ahead,
                default=floor
            )

        # An idle elevator has no current sweep.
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

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

        Returns:
            Estimated number of simulation steps until pickup.

        Notes:
            This is an approximate estimate.

            It ignores:
              - Intermediate boarding delays.
              - Intermediate dropoff delays.
              - Future passenger requests.
              - Capacity constraints during the journey.

            Eligibility is checked by select_elevator()
            before this method is called.
        """

        # Current elevator position.
        current = elevator.current_floor

        # Passenger pickup floor.
        pickup = passenger.source

        # Current elevator direction.
        direction = elevator.direction

        # Direction requested by the passenger.
        requested_direction = passenger.direction

        # ----------------------------------------------------
        # Case 1: Elevator is IDLE
        # ----------------------------------------------------

        # An idle elevator can travel directly toward
        # the passenger's pickup floor.
        if direction == elevator.IDLE:

            return abs(
                pickup - current
            )

        # ----------------------------------------------------
        # Case 2: Elevator moving UP
        # ----------------------------------------------------

        if direction == elevator.UP:

            # If the elevator is below the passenger
            # and the passenger wants to travel upward,
            # the elevator can pick up the passenger
            # while continuing its current direction.
            if (
                pickup >= current
                and requested_direction == elevator.UP
            ):

                return pickup - current

            # Otherwise, estimate the time required
            # to finish the upward sweep and return
            # to the passenger's pickup floor.
            endpoint = self.get_sweep_endpoint(elevator)

            return (
                abs(endpoint - current)
                + abs(endpoint - pickup)
            )

        # ----------------------------------------------------
        # Case 3: Elevator moving DOWN
        # ----------------------------------------------------

        if direction == elevator.DOWN:

            # If the elevator is above the passenger
            # and the passenger wants to travel downward,
            # the elevator can pick up the passenger
            # while continuing its current direction.
            if (
                pickup <= current
                and requested_direction == elevator.DOWN
            ):

                return current - pickup

            # Otherwise, estimate finishing the downward
            # sweep and returning to the pickup floor.
            endpoint = self.get_sweep_endpoint(elevator)

            return (
                abs(endpoint - current)
                + abs(endpoint - pickup)
            )

        # Reject unsupported elevator direction values.
        raise ValueError(
            "Invalid elevator direction"
        )

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the eligible elevator with the smallest
        estimated passenger pickup waiting time.

        Eligibility is determined by System.

        An elevator is eligible only if it can transport
        the passenger directly from source to destination
        without requiring a transfer.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            The eligible Elevator object with the smallest
            estimated pickup waiting time.

        Ties are resolved by choosing the first eligible
        elevator in System's elevator collection.

        Raises:
            ValueError:
                If no elevator can serve the passenger.
        """

        # ----------------------------------------------------
        # Retrieve eligible elevators
        # ----------------------------------------------------

        # System determines which elevators can transport
        # the passenger without requiring a transfer.
        #
        # This allows the scheduler to support:
        #   - Identical elevators.
        #   - Zoned elevators.
        #   - Express elevators.
        #   - Hybrid elevator configurations.
        eligible = self.system.eligible_elevators(passenger)

        # ----------------------------------------------------
        # Validate eligibility
        # ----------------------------------------------------

        # If no elevator can serve both the source and
        # destination, the journey cannot be assigned.
        if not eligible:

            raise ValueError(
                "No eligible elevators available"
            )

        # ----------------------------------------------------
        # Select elevator with minimum estimated wait
        # ----------------------------------------------------

        # Evaluate the estimated pickup waiting time
        # for every eligible elevator.
        #
        # min() selects the first eligible elevator
        # when multiple elevators have equal estimates.
        #
        # This method only selects an elevator.
        # System.assign_elevator() registers the passenger.
        return min(
            eligible,
            key=lambda elevator: (
                self.estimate_wait_time(
                    elevator,
                    passenger
                )
            )
        )
