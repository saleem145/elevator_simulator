from .base_direction_heuristic import BaseDirectionHeuristic

class LongestWaitingPassengerHeuristic(BaseDirectionHeuristic):
    """
    Implements a direction-selection heuristic that prioritizes
    passengers who have been waiting the longest.

    Direction selection follows these rules:

      1. Return IDLE if no passengers are waiting.

      2. Prioritize passengers at the current floor.
         UP requests take precedence over DOWN requests.

      3. Continue in the current direction if waiting
         passengers exist at floors ahead.

      4. Otherwise, move toward the passenger with the
         earliest request time (longest waiting time).

    This heuristic considers only waiting passengers.
    Onboard passenger destinations are not considered.

    The heuristic does not modify elevator state.
    It only returns the desired direction.
    """

    def __init__(self, elevator):
        """
        Initialize the heuristic.

        Args:
            elevator: Elevator associated with this heuristic.
        """

        super().__init__(elevator)

    # --------------------------------------------------------
    # Direction selection
    # --------------------------------------------------------

    def compute_direction(self):
        """
        Determine the elevator's next direction.

        Returns:
            Elevator.UP, Elevator.DOWN, or Elevator.IDLE.
        """

        elevator = self.elevator
        floor = elevator.current_floor

        # ----------------------------------------------------
        # Rule 1: No waiting passengers
        # ----------------------------------------------------

        if not elevator.has_waiting_passengers():
            return elevator.IDLE

        # ----------------------------------------------------
        # Rule 2: Prioritize current-floor requests
        # ----------------------------------------------------

        # UP requests take precedence over DOWN requests.
        if elevator.waiting_up.count(floor):
            return elevator.UP

        if elevator.waiting_down.count(floor):
            return elevator.DOWN

        # ----------------------------------------------------
        # Rule 3: Maintain current direction
        # ----------------------------------------------------

        # Continue upward if waiting requests exist above.
        if elevator.direction == elevator.UP:

            if (
                elevator.waiting_up.next_floor_up(floor)
                is not None
                or
                elevator.waiting_down.next_floor_up(floor)
                is not None
            ):
                return elevator.UP

        # Continue downward if waiting requests exist below.
        if elevator.direction == elevator.DOWN:

            if (
                elevator.waiting_up.next_floor_down(floor)
                is not None
                or
                elevator.waiting_down.next_floor_down(floor)
                is not None
            ):
                return elevator.DOWN

        # ----------------------------------------------------
        # Rule 4: Select the longest-waiting passenger
        # ----------------------------------------------------

        # Find the waiting passenger with the earliest
        # request_time across both waiting collections.
        #
        # PassengerCollection.get(floor) returns the
        # passengers waiting at the specified floor.

        oldest_passenger = None

        for collection in (
            elevator.waiting_up,
            elevator.waiting_down
        ):

            # Examine all floors containing waiting passengers.
            for waiting_floor in collection.floors():

                # Examine passengers waiting at this floor.
                for passenger in collection.get(waiting_floor):

                    # An earlier request time means the
                    # passenger has waited longer.
                    if (
                        oldest_passenger is None
                        or passenger.request_time
                        < oldest_passenger.request_time
                    ):
                        oldest_passenger = passenger

        # At least one waiting passenger must exist,
        # because the empty-collection case was handled
        # by Rule 1.
        target_floor = oldest_passenger.source

        # Move toward the longest-waiting passenger.
        return (
            elevator.UP
            if target_floor > floor
            else elevator.DOWN
        )
