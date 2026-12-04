
from .base_direction_heuristic import BaseDirectionHeuristic


class NearestRequestHeuristic(BaseDirectionHeuristic):
    """
    Implements a direction-selection heuristic for an elevator.

    The heuristic determines the direction of travel based on
    the elevator's current floor, direction, and waiting
    passenger requests.

    Direction selection follows these rules, in priority order:

      1. Remain IDLE if no passengers are waiting.

      2. Prioritize passengers waiting at the current floor.
         UP requests take precedence over DOWN requests.

      3. Continue in the current direction if there are
         waiting passengers at floors ahead.

      4. Otherwise, move toward the nearest floor containing
         waiting passengers.

    The heuristic considers only waiting passengers.
    Onboard passenger destinations are not considered.

    The heuristic does not modify the elevator's state.
    It only returns the desired direction of travel.
    """

    def __init__(self, elevator):
        """
        Initialize the nearest-request heuristic.

        Args:
            elevator: Elevator object associated with
                      this heuristic.

        The base class stores a reference to the elevator,
        allowing the heuristic to inspect its current state.
        """

        super().__init__(elevator)

    # --------------------------------------------------------
    # Direction selection
    # --------------------------------------------------------

    def compute_direction(self):
        """
        Determine the elevator's next direction of travel.

        Returns:
            Elevator.UP if the elevator should move upward.
            Elevator.DOWN if the elevator should move downward.
            Elevator.IDLE if no waiting passengers exist.

        The algorithm favors the current direction when
        requests exist ahead, avoiding unnecessary reversals.

        When no requests exist ahead, it selects the nearest
        waiting floor regardless of passenger direction.
        """

        # Reference the elevator associated with this heuristic.
        elevator = self.elevator

        # Current position of the elevator.
        floor = elevator.current_floor

        # ----------------------------------------------------
        # Rule 1: No waiting passengers
        # ----------------------------------------------------

        # If there are no passengers waiting for this elevator,
        # there is no pickup request to service.
        if not elevator.has_waiting_passengers():
            return elevator.IDLE

        # ----------------------------------------------------
        # Rule 2: Prioritize requests at the current floor
        # ----------------------------------------------------

        # If passengers at the current floor want to travel UP,
        # select the upward direction.
        #
        # UP requests take precedence if passengers are
        # waiting in both directions at this floor.
        if elevator.waiting_up.count(floor):
            return elevator.UP

        # Otherwise, if passengers at the current floor want
        # to travel DOWN, select the downward direction.
        if elevator.waiting_down.count(floor):
            return elevator.DOWN

        # ----------------------------------------------------
        # Rule 3: Maintain the current direction
        # ----------------------------------------------------

        # If the elevator is travelling UP, continue upward
        # as long as at least one waiting passenger exists
        # at a higher floor.
        #
        # Both UP and DOWN waiting queues are considered,
        # since the elevator may need to travel upward to
        # reach a passenger requesting downward travel.
        if elevator.direction == elevator.UP:

            if (
                elevator.waiting_up.next_floor_up(floor)
                is not None
                or
                elevator.waiting_down.next_floor_up(floor)
                is not None
            ):
                return elevator.UP

        # Similarly, if the elevator is travelling DOWN,
        # continue downward while waiting passengers exist
        # at lower floors.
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
        # Rule 4: Move toward the nearest waiting passenger
        # ----------------------------------------------------

        # No passengers are waiting at the current floor,
        # and no requests remain ahead in the current direction.
        #
        # Collect all pickup floors containing waiting
        # passengers, regardless of their desired direction.
        floors = (
            elevator.waiting_up.floors()
            + elevator.waiting_down.floors()
        )

        # Select the floor with the smallest absolute
        # distance from the elevator's current position.
        #
        # min() selects the first floor in case of equal
        # distances. Since both floor lists are sorted,
        # the tie-breaking behavior depends on their order.
        nearest = min(
            floors,
            key=lambda f: abs(f - floor)
        )

        # Travel toward the selected pickup floor.
        #
        # The nearest floor cannot equal the current floor,
        # because current-floor requests were handled above.
        return (
            elevator.UP
            if nearest > floor
            else elevator.DOWN
        )
