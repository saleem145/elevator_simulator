from .cost_based_scheduler import CostBasedScheduler


class OnboardPassengerCountScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator with
    the smallest number of onboard passengers.

    The cost function is:

        cost = number of onboard passengers

    The scheduler considers:
      - Passengers travelling upward.
      - Passengers travelling downward.

    Passengers waiting to board are not included
    in the cost calculation.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    When multiple elevators have the same number
    of onboard passengers, the first eligible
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
        currently onboard the elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

                This argument is retained to satisfy
                the CostBasedScheduler interface.

        Returns:
            Number of onboard passengers.

        Notes:
            Passengers waiting for pickup are excluded.

            The count includes passengers travelling
            in either direction.

            Elevator eligibility is checked by
            CostBasedScheduler.select_elevator().
        """

        return elevator.travelling_passenger_count()
