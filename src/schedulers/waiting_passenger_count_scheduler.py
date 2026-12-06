from .cost_based_scheduler import CostBasedScheduler


class WaitingPassengerCountScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator with
    the smallest number of waiting passengers.

    The cost function is:

        cost = number of waiting passengers

    The scheduler considers:
      - Passengers waiting to travel upward.
      - Passengers waiting to travel downward.

    Passengers already onboard are not included
    in the cost calculation.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    When multiple elevators have the same number
    of waiting passengers, the first eligible
    elevator is selected.

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    The scheduler does not modify elevator state
    or passenger queues.
    """

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the cost of assigning a passenger
        to a particular elevator.

        The cost is the total number of passengers
        currently waiting for pickup.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

                This argument is retained to satisfy
                the CostBasedScheduler interface.

        Returns:
            Number of waiting passengers.

        Notes:
            Passengers already onboard are excluded.

            The count includes passengers waiting
            in both upward and downward directions.

            Elevator eligibility is checked by
            CostBasedScheduler.select_elevator().
        """

        return elevator.waiting_passenger_count()
