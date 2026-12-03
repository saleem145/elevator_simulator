from collections import defaultdict, deque

class Passenger:

    UP = 1
    DOWN = -1

    def __init__(self, passenger_id, source, destination, request_time):

        if source == destination:
            raise ValueError("Source and destination cannot be the same")

        if source < 0 or destination < 0:
            raise ValueError("Floor numbers cannot be negative")

        if request_time < 0:
            raise ValueError("Request time cannot be negative")

        self.id = passenger_id
        self.source = source
        self.destination = destination
        self.request_time = request_time

        self.pickup_time = None
        self.dropoff_time = None

    def board(self, current_time):

        if self.pickup_time is not None:
            raise ValueError("Passenger has already boarded")

        if current_time < self.request_time:
            raise ValueError("Cannot board before request time")

        self.pickup_time = current_time

    def dropoff(self, current_time):

        if self.pickup_time is None:
            raise ValueError("Passenger has not boarded")

        if self.dropoff_time is not None:
            raise ValueError("Passenger already dropped off")

        if current_time < self.pickup_time:
            raise ValueError("Invalid dropoff time")

        self.dropoff_time = current_time

    @property
    def direction(self):
        if self.destination > self.source:
            return self.UP
        else:    
            return self.DOWN

    @property
    def wait_time(self):

        if self.pickup_time is None:
            return None

        return self.pickup_time - self.request_time

    @property
    def travel_time(self):

        if self.dropoff_time is None:
            return None

        return self.dropoff_time - self.pickup_time

    @property
    def total_time(self):

        if self.dropoff_time is None:
            return None

        return self.dropoff_time - self.request_time

    @property
    def is_waiting(self):
        return self.pickup_time is None

    @property
    def is_onboard(self):
        return (self.pickup_time is not None and self.dropoff_time is None)

    @property
    def is_completed(self):
        return self.dropoff_time is not None

    def __repr__(self):

        return (f"Passenger(id={self.id}, "
                f"source={self.source}, "
                f"destination={self.destination})")
