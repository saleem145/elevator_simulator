from .base_scheduler import BaseScheduler


class EstimatedTravelTimeScheduler(BaseScheduler):
    """
    Select the eligible elevator with the shortest
    estimated passenger travel time.

    Travel time includes:
      - Direct travel distance.
      - Estimated intermediate stops.

    Pickup waiting time is not considered.
    """

    def __init__(self, system):
        super().__init__(system)

    def estimate_stops(self, elevator, passenger):
        """
        Estimate distinct intermediate stops.

        Consider:
          - Onboard passenger destinations in the
            requested travel direction.
          - Pickup floors of waiting passengers travelling
            in the same direction.
          - Destinations of those waiting passengers.

        Only floors strictly between source and destination
        are counted.

        Capacity constraints are not explicitly modeled.
        """

        lower = min(passenger.source, passenger.destination)
        upper = max(passenger.source, passenger.destination)

        stops = set()

        # Select collections matching the passenger's direction.
        if passenger.direction == elevator.UP:
            travelling = elevator.travelling_up
            waiting = elevator.waiting_up
        else:
            travelling = elevator.travelling_down
            waiting = elevator.waiting_down

        # Existing onboard passenger destinations.
        for floor in travelling.floors():
            if lower < floor < upper:
                stops.add(floor)

        # Waiting passengers travelling in the same direction.
        for pickup_floor in waiting.floors():

            if not lower < pickup_floor < upper:
                continue

            stops.add(pickup_floor)

            # Destinations of waiting passengers.
            for waiting_passenger in waiting.get(pickup_floor):

                destination = waiting_passenger.destination

                if lower < destination < upper:
                    stops.add(destination)

        return len(stops)

    def estimate_travel_time(self, elevator, passenger):
        """
        Estimate travel time after the passenger boards.

        Each floor travelled costs one simulation step.
        Each intermediate stop adds one additional step.
        """

        distance = abs(
            passenger.destination - passenger.source
        )

        return distance + self.estimate_stops(
            elevator,
            passenger
        )

    def select_elevator(self, passenger):
        """
        Select the eligible elevator with the smallest
        estimated travel time.

        Ties are resolved by eligible elevator order.
        """

        eligible = self.system.eligible_elevators(passenger)

        if not eligible:
            raise ValueError(
                "No eligible elevators available"
            )

        return min(
            eligible,
            key=lambda elevator: self.estimate_travel_time(
                elevator,
                passenger
            )
        )