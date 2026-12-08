from .cost_based_scheduler import CostBasedScheduler


class FairnessBoardingOrderScheduler(CostBasedScheduler):
    """
    Assign passengers to eligible elevators based on
    estimated boarding-order fairness.

    The scheduler attempts to preserve the priority
    of passengers already waiting for an elevator.

    A newly arriving passenger should generally board
    after passengers who have already been waiting.

    The cost function is:

        cost = passengers_after / (waiting_count + 1)

    where:

        passengers_after:
            Number of existing waiting passengers
            estimated to board after the incoming passenger.

        waiting_count:
            Total number of existing waiting passengers
            assigned to the elevator.

    The denominator includes the incoming passenger,
    preventing division by zero.

    Lower costs are preferred.

    A cost of zero indicates that no existing waiting
    passenger is expected to board after the incoming
    passenger.

    The scheduler considers:
      - Current elevator floor.
      - Current elevator direction.
      - Incoming passenger pickup floor.
      - Incoming passenger requested direction.
      - Existing upward waiting passengers.
      - Existing downward waiting passengers.

    Boarding order is approximated using directional
    sweeps.

    The scheduler does not:
      - Modify elevator state.
      - Modify passenger queues.
      - Model elevator capacity constraints.
      - Simulate intermediate stops.
      - Predict future passenger requests.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    Ties are resolved using the order returned by
    System.eligible_elevators().

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    Notes:
        This scheduler encourages boarding-order fairness,
        but does not enforce strict first-come,
        first-served scheduling.

        Actual boarding order depends on the elevator's
        direction heuristic and future requests.
    """

    # --------------------------------------------------------
    # Determine initial elevator direction
    # --------------------------------------------------------

    def get_initial_direction(self, elevator, passenger):
        """
        Determine the direction used to estimate
        the elevator's boarding sequence.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Incoming passenger requesting service.

        Returns:
            Elevator.UP or Elevator.DOWN.

        Rules:
            1. A moving elevator retains its direction.

            2. An idle elevator moves toward the
               incoming passenger's pickup floor.

            3. If the incoming passenger is already
               at the elevator's current floor,
               use the passenger's requested direction.

        The method does not modify elevator state.
        """

        # ----------------------------------------------------
        # Moving elevator
        # ----------------------------------------------------

        if elevator.direction != elevator.IDLE:
            return elevator.direction

        # ----------------------------------------------------
        # Idle elevator: passenger above
        # ----------------------------------------------------

        if passenger.source > elevator.current_floor:
            return elevator.UP

        # ----------------------------------------------------
        # Idle elevator: passenger below
        # ----------------------------------------------------

        if passenger.source < elevator.current_floor:
            return elevator.DOWN

        # ----------------------------------------------------
        # Idle elevator: passenger at current floor
        # ----------------------------------------------------

        return passenger.direction

    # --------------------------------------------------------
    # Estimate boarding-order key
    # --------------------------------------------------------

    def boarding_key(
        self,
        elevator,
        pickup_floor,
        requested_direction,
        initial_direction
    ):
        """
        Return a sortable key describing the estimated
        boarding order of a passenger.

        Args:
            elevator:
                Elevator being evaluated.

            pickup_floor:
                Floor where the passenger is waiting.

            requested_direction:
                Direction requested by the passenger.

            initial_direction:
                Direction used to begin the estimated
                boarding sequence.

        Returns:
            tuple:
                (sweep, floor_order)

        Smaller keys represent earlier boarding.

        The boarding sequence is divided into
        three directional sweeps.

        ----------------------------------------------------
        Initial direction UP
        ----------------------------------------------------

        Sweep 0:
            Upward passengers at or above the
            elevator's current floor.

            Served in ascending floor order.

        Sweep 1:
            Downward passengers.

            Served in descending floor order.

        Sweep 2:
            Remaining upward passengers below
            the elevator's current floor.

            Served in ascending floor order.

        ----------------------------------------------------
        Initial direction DOWN
        ----------------------------------------------------

        Sweep 0:
            Downward passengers at or below the
            elevator's current floor.

            Served in descending floor order.

        Sweep 1:
            Upward passengers.

            Served in ascending floor order.

        Sweep 2:
            Remaining downward passengers above
            the elevator's current floor.

            Served in descending floor order.

        Notes:
            This is an approximate directional ordering.

            It assumes the elevator completes its
            current directional sweep before reversing.

            Actual boarding order may differ depending
            on the elevator's direction heuristic.
        """

        current = elevator.current_floor

        # ----------------------------------------------------
        # Initial direction UP
        # ----------------------------------------------------

        if initial_direction == elevator.UP:

            # Upward passengers ahead of the elevator
            # are served during the current upward sweep.
            if (
                requested_direction == elevator.UP
                and pickup_floor >= current
            ):
                return (0, pickup_floor)

            # Downward passengers are served during
            # the first reverse sweep.
            if requested_direction == elevator.DOWN:
                return (1, -pickup_floor)

            # Upward passengers behind the elevator
            # require another upward sweep.
            return (2, pickup_floor)

        # ----------------------------------------------------
        # Initial direction DOWN
        # ----------------------------------------------------

        if initial_direction == elevator.DOWN:

            # Downward passengers ahead of the elevator
            # are served during the current downward sweep.
            if (
                requested_direction == elevator.DOWN
                and pickup_floor <= current
            ):
                return (0, -pickup_floor)

            # Upward passengers are served during
            # the first reverse sweep.
            if requested_direction == elevator.UP:
                return (1, pickup_floor)

            # Downward passengers behind the elevator
            # require another downward sweep.
            return (2, -pickup_floor)

        # ----------------------------------------------------
        # Invalid direction
        # ----------------------------------------------------

        raise ValueError(
            "Invalid elevator direction"
        )

    # --------------------------------------------------------
    # Count passengers boarding after incoming passenger
    # --------------------------------------------------------

    def passengers_boarding_after(self, elevator, passenger):
        """
        Count existing waiting passengers estimated
        to board after the incoming passenger.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Incoming passenger requesting service.

        Returns:
            int:
                Number of existing waiting passengers
                expected to board after the new passenger.

        Procedure:
            1. Determine the initial elevator direction.

            2. Calculate the incoming passenger's
               estimated boarding-order key.

            3. Examine waiting_up and waiting_down.

            4. Calculate the boarding-order key for
               each existing waiting floor.

            5. Count passengers whose boarding key
               is strictly greater than the incoming
               passenger's key.

        Passengers waiting at the same pickup floor
        and travelling in the same direction are
        treated as boarding together.

        Therefore, passengers with the same boarding
        key are not counted as boarding after the
        incoming passenger.

        The method does not modify passenger queues
        or elevator state.
        """

        # ----------------------------------------------------
        # Determine initial direction
        # ----------------------------------------------------

        initial_direction = self.get_initial_direction(
            elevator,
            passenger
        )

        # ----------------------------------------------------
        # Incoming passenger boarding key
        # ----------------------------------------------------

        new_key = self.boarding_key(
            elevator,
            passenger.source,
            passenger.direction,
            initial_direction
        )

        # Number of existing passengers boarding later.
        passengers_after = 0

        # ----------------------------------------------------
        # Examine both waiting directions
        # ----------------------------------------------------

        for waiting, direction in (
            (elevator.waiting_up, elevator.UP),
            (elevator.waiting_down, elevator.DOWN)
        ):

            # Each collection groups passengers
            # by their pickup floor.
            for floor in waiting.floors():

                # Estimate when existing passengers
                # at this floor would board.
                existing_key = self.boarding_key(
                    elevator,
                    floor,
                    direction,
                    initial_direction
                )

                # ------------------------------------------------
                # Count passengers boarding strictly later
                # ------------------------------------------------

                if existing_key > new_key:

                    passengers_after += waiting.count(
                        floor
                    )

        return passengers_after

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate boarding-order fairness cost
        for assigning a passenger to an elevator.

        Args:
            elevator:
                Eligible elevator being evaluated.

            passenger:
                Incoming passenger requesting service.

        Returns:
            float:
                Fraction of existing waiting passengers
                estimated to board after the incoming
                passenger.

        Formula:

            cost = passengers_after / (waiting_count + 1)

        The incoming passenger is included in the
        denominator but not the numerator.

        Interpretation:

            cost = 0:
                No existing waiting passengers
                are expected to board later.

            cost approaching 1:
                Most existing waiting passengers
                are expected to board later.

        A lower cost indicates better boarding-order
        fairness under this scheduler's objective.

        The scheduler does not include onboard
        passengers because they have already boarded.

        Elevator eligibility is handled by the
        inherited select_elevator() implementation.
        """

        # ----------------------------------------------------
        # Count existing passengers boarding later
        # ----------------------------------------------------

        passengers_after = self.passengers_boarding_after(
            elevator,
            passenger
        )

        # ----------------------------------------------------
        # Total existing waiting passengers
        # ----------------------------------------------------

        waiting_count = elevator.waiting_passenger_count()

        # ----------------------------------------------------
        # Return normalized fairness cost
        # ----------------------------------------------------

        return passengers_after / (waiting_count + 1)
