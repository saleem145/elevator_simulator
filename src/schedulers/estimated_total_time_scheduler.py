from .estimated_wait_time_scheduler import EstimatedWaitTimeScheduler
from .estimated_travel_time_scheduler import EstimatedTravelTimeScheduler


class EstimatedTotalTimeScheduler(
    EstimatedWaitTimeScheduler,
    EstimatedTravelTimeScheduler
):
    """
    Assign passengers to the eligible elevator with the
    smallest estimated total passenger time.

    Total passenger time consists of:
      - Estimated waiting time until pickup.
      - Estimated travel time from pickup to destination.

    Waiting time is calculated using the implementation
    provided by EstimatedWaitTimeScheduler.

    Travel time is calculated using the implementation
    provided by EstimatedTravelTimeScheduler.

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    Only elevators capable of serving the passenger's
    complete journey without requiring a transfer
    are considered.

    This scheduler does not modify elevator state.
    System remains responsible for passenger registration.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, system):
        """
        Initialize the estimated total-time scheduler.

        Args:
            system:
                System instance managing the elevators.

        Both parent schedulers inherit from BaseScheduler.

        Python's method resolution order ensures that
        BaseScheduler.__init__() is called only once
        because both parents use cooperative super().
        """

        super().__init__(system)

    # --------------------------------------------------------
    # Estimate total passenger time
    # --------------------------------------------------------

    def estimate_total_time(self, elevator, passenger):
        """
        Estimate total passenger time from request
        to dropoff.

        Total time consists of:
          - Estimated waiting time until pickup.
          - Estimated travel time after pickup.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

        Returns:
            Estimated total passenger time.
        """

        # ----------------------------------------------------
        # Estimate pickup waiting time
        # ----------------------------------------------------

        # Reuse the waiting-time estimation algorithm
        # implemented by EstimatedWaitTimeScheduler.
        waiting_time = self.estimate_wait_time(
            elevator,
            passenger
        )

        # ----------------------------------------------------
        # Estimate travel time
        # ----------------------------------------------------

        # Reuse the travel-time estimation algorithm
        # implemented by EstimatedTravelTimeScheduler.
        #
        # This includes direct travel distance and
        # estimated intermediate stops.
        travel_time = self.estimate_travel_time(
            elevator,
            passenger
        )

        # ----------------------------------------------------
        # Estimate total time
        # ----------------------------------------------------

        return waiting_time + travel_time

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the eligible elevator with the smallest
        estimated total passenger time.

        Eligibility is determined by System.

        Ties are resolved using the order of elevators
        returned by System.eligible_elevators().

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            Selected Elevator object.

        Raises:
            ValueError:
                If no eligible elevator exists.
        """

        # ----------------------------------------------------
        # Retrieve eligible elevators
        # ----------------------------------------------------

        eligible = self.system.eligible_elevators(passenger)

        # ----------------------------------------------------
        # Validate eligibility
        # ----------------------------------------------------

        if not eligible:
            raise ValueError(
                "No eligible elevators available"
            )

        # ----------------------------------------------------
        # Select elevator minimizing total time
        # ----------------------------------------------------

        return min(
            eligible,
            key=lambda elevator: (
                self.estimate_total_time(
                    elevator,
                    passenger
                )
            )
        )
