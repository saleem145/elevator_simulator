
import pandas as pd

from .elevator import Elevator
from .schedulers import get_scheduler


class System:

    ELEVATOR_COLUMNS = [
        "time",
        "floor",
        "direction",
        "onboard_count",
        "waiting_up_count",
        "waiting_down_count",
        "boarded_count",
        "dropped_off_count",
    ]

    PASSENGER_COLUMNS = [
        "passenger_id",
        "elevator_id",
        "request_time",
        "source",
        "destination",
        "pickup_time",
        "dropoff_time",
        "wait_time",
        "travel_time",
        "total_time",
    ]

    def __init__(
        self,
        capacity,
        num_floors,
        num_elevators,
        heuristic,
        scheduler
    ):

        if num_elevators <= 0:
            raise ValueError("Number of elevators must be positive")

        if capacity <= 0:
            raise ValueError("Capacity must be positive")

        if num_floors <= 0:
            raise ValueError("Number of floors must be positive")

        scheduler_class = get_scheduler(scheduler)

        if scheduler_class is None:
            raise ValueError("Must specify valid scheduler")

        self.capacity = capacity
        self.num_floors = num_floors
        self.num_elevators = num_elevators

        self.elevators = [
            Elevator(i, capacity, num_floors, heuristic)
            for i in range(num_elevators)
        ]

        self.scheduler = scheduler_class(self.elevators)

        self.current_time = 0
        self.has_run = False

    # --------------------------------------------------------
    # Elevator assignment
    # --------------------------------------------------------

    def assign_elevator(self, passenger):

        elevator = self.scheduler.select_elevator(passenger)

        elevator.add_waiting_passenger(passenger)

        return elevator

    # --------------------------------------------------------
    # Simulation update
    # --------------------------------------------------------

    def update(self, current_time):

        if current_time != self.current_time:
            raise ValueError("Unexpected simulation time")

        events = []

        for elevator in self.elevators:

            event = elevator.update(current_time)

            events.append({
                "elevator_id": elevator.id,
                **event
            })

        self.current_time += 1

        return events

    # --------------------------------------------------------
    # Simulation status
    # --------------------------------------------------------

    def has_pending_work(self):

        return any(
            elevator.has_waiting_passengers()
            or elevator.has_onboard_passengers()
            for elevator in self.elevators
        )

    # --------------------------------------------------------
    # Simulation runner
    # --------------------------------------------------------

    def run(self, requests, max_time=100000):

        if self.has_run or self.current_time != 0:
            raise ValueError("Simulation has already started")

        if max_time <= 0:
            raise ValueError("max_time must be positive")

        requests = sorted(
            requests,
            key=lambda p: p.request_time
        )

        # Validate requests before starting.
        ids = set()

        for passenger in requests:

            if passenger.id in ids:
                raise ValueError("Duplicate passenger ID")

            ids.add(passenger.id)

            if passenger.request_time < 0:
                raise ValueError("Invalid request time")

            if not 0 <= passenger.source < self.num_floors:
                raise ValueError("Invalid source floor")

            if not 0 <= passenger.destination < self.num_floors:
                raise ValueError("Invalid destination floor")

            if passenger.source == passenger.destination:
                raise ValueError("Source equals destination")

            if not passenger.is_waiting:
                raise ValueError("Passenger already boarded")

        # Local simulation data.
        elevator_logs = [
            [] for _ in range(self.num_elevators)
        ]

        passenger_elevators = {}

        next_request = 0

        self.has_run = True

        while (
            next_request < len(requests)
            or self.has_pending_work()
        ):

            if self.current_time >= max_time:
                raise RuntimeError(
                    "Simulation exceeded maximum time"
                )

            # Activate requests at current time.
            while (
                next_request < len(requests)
                and requests[next_request].request_time
                    == self.current_time
            ):

                passenger = requests[next_request]

                elevator = self.assign_elevator(passenger)

                passenger_elevators[passenger.id] = elevator.id

                next_request += 1

            # Advance elevators.
            current_time = self.current_time
            events = self.update(current_time)

            # Record elevator states after update.
            for i, (elevator, event) in enumerate(
                zip(self.elevators, events)
            ):

                elevator_logs[i].append({
                    "time": current_time,
                    "floor": elevator.current_floor,
                    "direction": elevator.direction,
                    "onboard_count":
                        elevator.travelling_passenger_count(),
                    "waiting_up_count":
                        elevator.waiting_passenger_count(
                            direction=Elevator.UP
                        ),
                    "waiting_down_count":
                        elevator.waiting_passenger_count(
                            direction=Elevator.DOWN
                        ),
                    "boarded_count": len(event["boarded"]),
                    "dropped_off_count": len(event["dropped_off"]),
                })

        if not all(p.is_completed for p in requests):
            raise RuntimeError(
                "Simulation ended with incomplete passengers"
            )

        # ----------------------------------------------------
        # Construct elevator DataFrames
        # ----------------------------------------------------

        elevator_dfs = [
            pd.DataFrame(
                log,
                columns=self.ELEVATOR_COLUMNS
            )
            for log in elevator_logs
        ]

        # ----------------------------------------------------
        # Construct passenger DataFrame
        # ----------------------------------------------------

        passenger_records = []

        for passenger in requests:

            passenger_records.append({
                "passenger_id": passenger.id,
                "elevator_id":
                    passenger_elevators[passenger.id],
                "request_time": passenger.request_time,
                "source": passenger.source,
                "destination": passenger.destination,
                "pickup_time": passenger.pickup_time,
                "dropoff_time": passenger.dropoff_time,
                "wait_time": passenger.wait_time,
                "travel_time": passenger.travel_time,
                "total_time": passenger.total_time,
            })

        passenger_df = pd.DataFrame(
            passenger_records,
            columns=self.PASSENGER_COLUMNS
        )

        return elevator_dfs, passenger_df

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    def __str__(self):

        return "\n".join(
            str(elevator)
            for elevator in self.elevators
        )
