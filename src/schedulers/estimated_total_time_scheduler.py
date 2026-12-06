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

    Elevator selection is inherited from CostBasedScheduler.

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

        Notes:
            Waiting-time estimation accounts for elevator
            position and direction.

            Travel-time estimation accounts for direct
            travel distance and estimated intermediate stops.

            Both estimates are approximate and do not
            explicitly simulate future passenger requests
            or capacity constraints.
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
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the estimated total passenger-time cost.

        This method overrides the cost() implementations
        inherited from EstimatedWaitTimeScheduler and
        EstimatedTravelTimeScheduler.

        The shared CostBasedScheduler.select_elevator()
        method calls this function for each eligible
        elevator and selects the minimum-cost elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

        Returns:
            Estimated waiting time plus travel time.
        """

        return self.estimate_total_time(
            elevator,
            passenger
        )
