from .passenger_count_onboard_scheduler import (
    PassengerCountOnboardScheduler
)
from .passenger_count_waiting_scheduler import (
    PassengerCountWaitingScheduler
)


class PassengerCountTotalScheduler(
    PassengerCountOnboardScheduler,
    PassengerCountWaitingScheduler
):
    """
    Assign passengers to the eligible elevator with
    the smallest total number of assigned passengers.

    Total passenger count includes:
      - Passengers currently onboard.
      - Passengers waiting for pickup.

    The scheduler supports optional normalization
    by elevator capacity.

    When normalize=True (default):

        cost = (
            onboard_passenger_count
            + waiting_passenger_count
        ) / elevator.capacity

    When normalize=False:

        cost = (
            onboard_passenger_count
            + waiting_passenger_count
        )

    Normalization allows comparisons between elevators
    with different passenger capacities.

    For example:

        Elevator A:
            Capacity = 4
            Onboard passengers = 2
            Waiting passengers = 3
            Total passengers = 5
            Normalized cost = 1.25

        Elevator B:
            Capacity = 10
            Onboard passengers = 3
            Waiting passengers = 4
            Total passengers = 7
            Normalized cost = 0.7

    With normalization enabled, Elevator B is preferred
    despite having more total assigned passengers.

    The scheduler considers:
      - Passengers travelling upward.
      - Passengers travelling downward.
      - Passengers waiting to travel upward.
      - Passengers waiting to travel downward.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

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

    The scheduler does not modify elevator state
    or passenger queues.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, normalize=True):
        """
        Initialize the total passenger count scheduler.

        Args:
            normalize:
                Whether to normalize the total passenger
                count by elevator capacity.

                True (default):
                    Return total assigned passengers
                    divided by elevator capacity.

                False:
                    Return the absolute number of
                    assigned passengers.

        System is attached separately using set_system().

        Both parent schedulers inherit from
        CostBasedScheduler.

        Python's method resolution order ensures
        CostBasedScheduler and BaseScheduler are
        initialized only once through cooperative super().
        """

        super().__init__(normalize=normalize)

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the total passenger-count cost
        for assigning a passenger to an elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Incoming passenger request.

                This argument is retained to satisfy
                the CostBasedScheduler interface.

        Returns:
            float or int:
                Normalized total passenger count
                when normalize=True.

                Absolute total passenger count
                when normalize=False.

        Raises:
            ValueError:
                If normalization is enabled and
                elevator capacity is not positive.

        Notes:
            Both onboard and waiting passengers
            contribute to the cost.

            The incoming passenger is not included
            until System assigns them to the elevator.

            Elevator eligibility is checked by
            CostBasedScheduler.select_elevator().
        """

        # ----------------------------------------------------
        # Retrieve onboard passenger count
        # ----------------------------------------------------

        onboard_count = (
            elevator.travelling_passenger_count()
        )

        # ----------------------------------------------------
        # Retrieve waiting passenger count
        # ----------------------------------------------------

        waiting_count = (
            elevator.waiting_passenger_count()
        )

        # ----------------------------------------------------
        # Calculate total passenger count
        # ----------------------------------------------------

        total_count = onboard_count + waiting_count

        # ----------------------------------------------------
        # Return absolute count if normalization disabled
        # ----------------------------------------------------

        if not self.normalize:
            return total_count

        # ----------------------------------------------------
        # Validate elevator capacity
        # ----------------------------------------------------

        if elevator.capacity <= 0:
            raise ValueError(
                "Elevator capacity must be positive"
            )

        # ----------------------------------------------------
        # Return normalized total passenger count
        # ----------------------------------------------------

        return total_count / elevator.capacity
