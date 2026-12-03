from .base_direction_heuristic import BaseDirectionHeuristic

class NearestRequestHeuristic(BaseDirectionHeuristic):

    def __init__(self, elevator):
        super().__init__(elevator)

    def compute_direction(self):

        elevator = self.elevator

        floor = elevator.current_floor

        if not elevator.has_waiting_passengers():
            return elevator.IDLE

        # Prioritize passengers at the current floor.
        if elevator.waiting_up.count(floor):
            return elevator.UP

        if elevator.waiting_down.count(floor):
            return elevator.DOWN

        # Continue in the current direction if requests exist ahead.
        if elevator.direction == elevator.UP:
            if (elevator.waiting_up.next_floor_up(floor) is not None or
                elevator.waiting_down.next_floor_up(floor) is not None):
                return elevator.UP

        if elevator.direction == elevator.DOWN:
            if (elevator.waiting_up.next_floor_down(floor) is not None or
                elevator.waiting_down.next_floor_down(floor) is not None):
                return elevator.DOWN

        # Otherwise, head toward the nearest waiting passenger.
        floors = elevator.waiting_up.floors() + elevator.waiting_down.floors()

        nearest = min(floors, key=lambda f: abs(f - floor))

        return elevator.UP if nearest > floor else elevator.DOWN
