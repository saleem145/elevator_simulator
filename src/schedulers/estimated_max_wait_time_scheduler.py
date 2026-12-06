from .cost_based_scheduler import CostBasedScheduler


class EstimatedMaxWaitTimeScheduler(CostBasedScheduler):
    """
    Assign passengers to the eligible elevator with
    the smallest maximum elapsed waiting time among
    its existing waiting passengers.

    For each elevator, examine all passengers in:
      - waiting_up
      - waiting_down

    For each waiting passenger:

        waiting_time = current_time - request_time

    The cost is the maximum waiting time across
    both collections.

    If an elevator has no waiting passengers,
    its cost is zero.

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    Elevator eligibility is determined by System.

    Elevator selection is inherited from
    CostBasedScheduler.

    The scheduler does not modify passenger queues
    or elevator state.
    """

    # --------------------------------------------------------
    # Estimate maximum waiting time
    # --------------------------------------------------------

    def estimate_max_wait_time(self, elevator):
        """
        Calculate the maximum elapsed waiting time
        among all passengers assigned to an elevator
        who have not yet boarded.

        Args:
            elevator:
                Elevator being evaluated.

        Returns:
            Maximum elapsed waiting time.

            Returns zero if no passengers are waiting.

        Notes:
            The calculation uses System.current_time.

            Only passengers in waiting_up and
            waiting_down are considered.

            Onboard passengers are excluded because
            their pickup waiting time has ended.
        """

        # ----------------------------------------------------
        # Retrieve current simulation time
        # ----------------------------------------------------

        current_time = self.system.current_time

        # Maximum waiting time encountered.
        max_wait_time = 0

        # ----------------------------------------------------
        # Examine both waiting queues
        # ----------------------------------------------------

        for waiting in (
            elevator.waiting_up,
            elevator.waiting_down
        ):

            # Each PassengerCollection groups passengers
            # by their pickup floor.
            for floor in waiting.floors():

                # Retrieve passengers waiting at this floor.
                for passenger in waiting.get(floor):

                    # Calculate elapsed waiting time.
                    wait_time = (
                        current_time
                        - passenger.request_time
                    )

                    # Update maximum waiting time.
                    max_wait_time = max(
                        max_wait_time,
                        wait_time
                    )

        return max_wait_time

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the maximum waiting-time cost
        for assigning a passenger to an elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                New passenger requesting service.

                The new passenger is not included in
                the waiting-time calculation because
                System has not yet assigned them.

        Returns:
            Maximum elapsed waiting time among
            existing waiting passengers.
        """

        return self.estimate_max_wait_time(elevator)
