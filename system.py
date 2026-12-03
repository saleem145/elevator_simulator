import csv
from statistics import mean

from elevator import Elevator
from round_robin_scheduler import RoundRobinScheduler

def get_scheduler(scheduler):

    if scheduler == "round_robin_scheduler":
        return RoundRobinScheduler

    return None


class System:

    def __init__(self, capacity, num_floors, num_elevators, scheduler):

        if num_elevators <= 0:
            raise ValueError("Number of elevators must be positive")

        if capacity <= 0:
            raise ValueError("Capacity must be positive")

        if num_floors <= 0:
            raise ValueError("Number of floors must be positive")

        self.capacity = capacity
        self.num_floors = num_floors
        self.num_elevators = num_elevators

        self.elevators = [
            Elevator(i, capacity, num_floors)
            for i in range(num_elevators)
        ]

        scheduler_class = get_scheduler(scheduler)
        if scheduler_class is None:
            raise ValueError("Must specify valid scheduler")

        self.scheduler = scheduler_class(self.elevators)

        self.passengers = []
        self.passenger_ids = set()

        self.current_time = 0
        self.position_log = []

    # --------------------------------------------------------
    # Elevator assignment
    # --------------------------------------------------------

    def assign_elevator(self, passenger):

        elevator = self.scheduler.select_elevator(passenger)

        elevator.add_waiting_passenger(passenger)

        return elevator

    # --------------------------------------------------------
    # Passenger requests
    # --------------------------------------------------------

    def add_request(self, passenger):
        """Accept and immediately assign a passenger request."""

        if passenger.id in self.passenger_ids:
            raise ValueError("Duplicate passenger ID")

        if passenger.request_time != self.current_time:
            raise ValueError("Invalid request time")

        if not 0 <= passenger.source < self.num_floors:
            raise ValueError("Invalid source floor")

        if not 0 <= passenger.destination < self.num_floors:
            raise ValueError("Invalid destination floor")

        if not passenger.is_waiting:
            raise ValueError("Passenger has already boarded")

        elevator = self.assign_elevator(passenger)

        self.passengers.append(passenger)
        self.passenger_ids.add(passenger.id)

        return elevator

    # --------------------------------------------------------
    # Simulation update
    # --------------------------------------------------------

    def update(self, current_time):
        """Advance all elevators by one simulation time step."""

        if current_time != self.current_time:
            raise ValueError("Unexpected simulation time")

        events = []

        for elevator in self.elevators:

            event = elevator.update(current_time)

            events.append({
                "elevator_id": elevator.id,
                **event
            })

        positions = {"time": current_time}

        for elevator in self.elevators:
            positions[f"elevator_{elevator.id}"] = (
                elevator.current_floor
            )

        self.position_log.append(positions)

        self.current_time += 1

        return events

    # --------------------------------------------------------
    # Simulation status
    # --------------------------------------------------------

    def has_pending_work(self):
        """Check for waiting or onboard passengers."""

        return any(
            elevator.has_waiting_passengers()
            or elevator.has_onboard_passengers()
            for elevator in self.elevators
        )

    def all_completed(self):
        """Check whether all accepted passengers completed."""

        return all(
            passenger.is_completed
            for passenger in self.passengers
        )

    # --------------------------------------------------------
    # Simulation runner
    # --------------------------------------------------------

    def run(self, requests, max_time=100000):
        """
        Run the simulation until all requests are served.

        requests: iterable of Passenger objects.
        max_time: maximum simulation time.
        """

        if self.current_time != 0 or self.passengers:
            raise ValueError("Simulation has already started")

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

        next_request = 0

        while (
            next_request < len(requests)
            or self.has_pending_work()
        ):

            if self.current_time >= max_time:
                raise RuntimeError(
                    "Simulation exceeded maximum time"
                )

            # Activate requests at the current time.
            while (
                next_request < len(requests)
                and requests[next_request].request_time
                    == self.current_time
            ):

                passenger = requests[next_request]

                self.add_request(passenger)

                next_request += 1

            # Advance every elevator.
            self.update(self.current_time)

        if not self.all_completed():
            raise RuntimeError(
                "Simulation ended with incomplete passengers"
            )

        return self.get_statistics()

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    @staticmethod
    def summarize_values(values):
        """Calculate minimum, maximum and average."""

        if not values:
            return {
                "min": None,
                "max": None,
                "average": None
            }

        return {
            "min": min(values),
            "max": max(values),
            "average": mean(values)
        }

    def get_statistics(self):
        """Return passenger summary statistics."""

        completed = [
            p for p in self.passengers
            if p.is_completed
        ]

        wait_times = [
            p.wait_time for p in completed
        ]

        travel_times = [
            p.travel_time for p in completed
        ]

        total_times = [
            p.total_time for p in completed
        ]

        return {
            "total_passengers": len(self.passengers),
            "completed_passengers": len(completed),
            "simulation_time": self.current_time,
            "wait_time": self.summarize_values(wait_times),
            "travel_time": self.summarize_values(travel_times),
            "total_time": self.summarize_values(total_times)
        }

    # --------------------------------------------------------
    # Output
    # --------------------------------------------------------

    def write_positions(self, filename):
        """Write elevator positions to CSV."""

        fieldnames = ["time"] + [
            f"elevator_{i}"
            for i in range(self.num_elevators)
        ]

        with open(filename, "w", newline="") as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames
            )

            writer.writeheader()
            writer.writerows(self.position_log)

    def print_statistics(self):
        """Print passenger summary statistics."""

        stats = self.get_statistics()

        print("\nSimulation Statistics")
        print("---------------------")

        print(
            "Total passengers:",
            stats["total_passengers"]
        )

        print(
            "Completed passengers:",
            stats["completed_passengers"]
        )

        print(
            "Simulation time:",
            stats["simulation_time"]
        )

        for name in ("wait_time", "travel_time", "total_time"):

            values = stats[name]

            print(f"\n{name}:")

            print("  Minimum:", values["min"])
            print("  Maximum:", values["max"])
            print("  Average:", values["average"])

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    def __str__(self):

        return "\n".join(
            str(elevator)
            for elevator in self.elevators
        )
