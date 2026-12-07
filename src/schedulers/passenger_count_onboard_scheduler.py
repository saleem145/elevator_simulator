from .cost_based_scheduler import CostBasedScheduler


class PassengerCountOnboardScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator with
    the smallest onboard passenger count or occupancy ratio.

    The scheduler supports optional normalization by
    elevator capacity.

    When normalize=True (default):

        cost = onboard_passenger_count / elevator.capacity

    When normalize=False:

        cost = onboard_passenger_count

    Normalization allows meaningful comparisons between
    elevators with different passenger capacities.

    For example:

        Elevator A:
            Capacity = 4
            Onboard passengers = 2
            Normalized cost = 0.5

        Elevator B:
            Capacity = 10
            Onboard passengers = 3
            Normalized cost = 0.3

    With normalization enabled, Elevator B is preferred
    despite having more onboard passengers.

    The scheduler considers passengers travelling in
    both upward and downward directions.

    Passengers waiting for pickup are excluded.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    Ties are resolved using the order returned by
    System.eligible_elevators().

    The scheduler does not modify elevator state
    or passenger queues.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, normalize=True):
        """
        Initialize the onboard passenger count scheduler.

        Args:
            normalize:
                Whether to normalize passenger count
                by elevator capacity.

                True (default):
                    Return the occupancy ratio.

                False:
                    Return the absolute onboard count.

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
                Normalized occupancy ratio when
                normalize=True.

                Absolute onboard passenger count
                when normalize=False.

        Raises:
            ValueError:
                If normalization is enabled and
                elevator capacity is not positive.

        Notes:
            Waiting passengers are excluded.

            The count includes passengers travelling
            in either direction.

            Eligibility is checked by the inherited
            select_elevator() method.
        """

        # Retrieve onboard passenger count.
        count = elevator.travelling_passenger_count()

        # Return the absolute count when normalization
        # is disabled.
        if not self.normalize:
            return count

        # Validate capacity before normalization.
        if elevator.capacity <= 0:
            raise ValueError(
                "Elevator capacity must be positive"
            )

        # Normalize onboard count by elevator capacity.
        return count / elevator.capacity
