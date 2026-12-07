from .cost_based_scheduler import CostBasedScheduler


class PassengerCountWaitingScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator with
    the smallest waiting passenger count or normalized
    waiting passenger count.

    The scheduler supports optional normalization by
    elevator capacity.

    When normalize=True (default):

        cost = waiting_passenger_count / elevator.capacity

    When normalize=False:

        cost = waiting_passenger_count

    Normalization allows comparisons between elevators
    with different passenger capacities.

    For example:

        Elevator A:
            Capacity = 4
            Waiting passengers = 2
            Normalized cost = 0.5

        Elevator B:
            Capacity = 10
            Waiting passengers = 3
            Normalized cost = 0.3

    With normalization enabled, Elevator B is preferred
    despite having more waiting passengers.

    The scheduler considers:
      - Passengers waiting to travel upward.
      - Passengers waiting to travel downward.

    Passengers already onboard are excluded.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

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

    The scheduler does not modify elevator state
    or passenger queues.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, normalize=True):
        """
        Initialize the waiting passenger count scheduler.

        Args:
            normalize:
                Whether to normalize the waiting passenger
                count by elevator capacity.

                True (default):
                    Return waiting passengers divided
                    by elevator capacity.

                False:
                    Return the absolute waiting count.

        System is attached separately using set_system().
        """

        super().__init__()

        self.normalize = normalize

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the cost of assigning a passenger
        to an eligible elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Incoming passenger request.

                This argument is retained to satisfy
                the CostBasedScheduler interface.

        Returns:
            float or int:
                Normalized waiting passenger count
                when normalize=True.

                Absolute waiting passenger count
                when normalize=False.

        Raises:
            ValueError:
                If normalization is enabled and
                elevator capacity is not positive.

        Notes:
            Onboard passengers are excluded.

            The count includes passengers waiting
            in both upward and downward directions.

            Eligibility is checked by the inherited
            select_elevator() method.
        """

        # Retrieve waiting passenger count.
        count = elevator.waiting_passenger_count()

        # Return the absolute count when normalization
        # is disabled.
        if not self.normalize:
            return count

        # Validate elevator capacity.
        if elevator.capacity <= 0:
            raise ValueError(
                "Elevator capacity must be positive"
            )

        # Normalize waiting count by elevator capacity.
        return count / elevator.capacity
