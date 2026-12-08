from .cost_based_scheduler import CostBasedScheduler


class OldestOutstandingRequestScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator whose
    most recent outstanding passenger request is oldest.

    The scheduler examines all passengers currently
    assigned to each elevator, including:

      - Passengers waiting to travel upward.
      - Passengers waiting to travel downward.
      - Passengers currently travelling upward.
      - Passengers currently travelling downward.

    For each elevator, the scheduler determines the
    latest request timestamp among all outstanding
    passengers.

    The cost function is:

        cost = latest_request_time - current_time

    where:

        latest_request_time:
            Maximum request_time among all passengers
            currently waiting or onboard the elevator.

        current_time:
            Current simulation time obtained from System.

    The scheduler selects the elevator with the
    smallest cost.

    This favors elevators whose newest outstanding
    passenger request is older than those assigned
    to other eligible elevators.

    Elevators with no waiting or onboard passengers
    receive a cost of negative infinity, ensuring
    that empty elevators are preferred.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    When multiple elevators have the same cost,
    the first eligible elevator is selected.

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    The scheduler does not modify:
      - Elevator position.
      - Elevator direction.
      - Passenger queues.
      - Passenger state.

    Notes:
        The scheduler does not maintain assignment
        history or assignment sequence numbers.

        Its cost is calculated dynamically from
        currently assigned passengers.

        Passengers who have completed their journeys
        are no longer included.

        This differs from a historical
        least-recently-assigned scheduler because
        completed assignments are forgotten.

        The scheduler uses the maximum request_time
        within each elevator, not the minimum.

        Consequently, it selects the elevator whose
        newest outstanding request is oldest, rather
        than the elevator containing the single
        oldest outstanding request.
    """

    # --------------------------------------------------------
    # Find latest outstanding request time
    # --------------------------------------------------------

    def latest_request_time(self, elevator):
        """
        Find the most recent request timestamp among
        all outstanding passengers assigned to an elevator.

        Args:
            elevator:
                Elevator being evaluated.

        Returns:
            int, float, or None:
                Maximum request_time among all waiting
                and onboard passengers.

                None if the elevator has no outstanding
                passengers.

        The following collections are examined:

            waiting_up
            waiting_down
            travelling_up
            travelling_down

        Every passenger in each collection is considered.

        The method does not modify passenger collections
        or elevator state.
        """

        # ----------------------------------------------------
        # Initialize latest request timestamp
        # ----------------------------------------------------

        latest = None

        # ----------------------------------------------------
        # Collect all outstanding passenger collections
        # ----------------------------------------------------

        collections = (
            elevator.waiting_up,
            elevator.waiting_down,
            elevator.travelling_up,
            elevator.travelling_down,
        )

        # ----------------------------------------------------
        # Examine all passengers
        # ----------------------------------------------------

        for collection in collections:

            # PassengerCollection groups passengers
            # by pickup or destination floor.
            for floor in collection.floors():

                # Retrieve passengers assigned to this floor.
                for existing_passenger in collection.get(floor):

                    request_time = (
                        existing_passenger.request_time
                    )

                    # ----------------------------------------
                    # Update latest request timestamp
                    # ----------------------------------------

                    if (
                        latest is None
                        or request_time > latest
                    ):
                        latest = request_time

        # ----------------------------------------------------
        # Return latest request timestamp
        # ----------------------------------------------------

        return latest

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the outstanding-request recency cost
        for assigning a passenger to an elevator.

        Args:
            elevator:
                Eligible elevator being evaluated.

            passenger:
                Incoming passenger requesting service.

                This argument is retained to satisfy
                the CostBasedScheduler interface.

        Returns:
            float:
                Difference between the latest outstanding
                request time and the current simulation time.

                Negative infinity if no passengers are
                currently waiting or onboard.

        Formula:

            cost = latest_request_time - current_time

        Interpretation:

            More negative cost:
                The newest outstanding request is older.

            Cost closer to zero:
                The elevator has received a more recent
                outstanding request.

            Negative infinity:
                No outstanding passengers exist.

        Lower costs are preferred.

        Elevator eligibility is checked by the inherited
        CostBasedScheduler.select_elevator() method.

        The method does not modify elevator state
        or passenger queues.
        """

        # ----------------------------------------------------
        # Find latest outstanding request
        # ----------------------------------------------------

        latest = self.latest_request_time(elevator)

        # ----------------------------------------------------
        # Prefer elevators with no outstanding passengers
        # ----------------------------------------------------

        if latest is None:
            return float("-inf")

        # ----------------------------------------------------
        # Calculate request recency cost
        # ----------------------------------------------------

        return latest - self.system.current_time
