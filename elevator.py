class Elevator:

    def __init__(self, id, capacity, min_floor, max_floor):

        self.id = id
        self.capacity = capacity
        self.min_floor = min_floor
        self.max_floor = max_floor
        self.floor = min_floor
        self.direction = 0
        self.passengers = 0
        self.stops = set([])

    def is_full(self):

        return self.passengers == self.capacity

    def add_stop(self, stop):

        if stop > self.floor:
            self.direction = 1
        if stop < self.floor:
            self.direction = -1
        self.stops.add(stop)

    def remove_stop(self, stop):

        self.stops.remove(stop)
        if len(self.stops) == 0:
            self.direction = 0

    def add_passenger(self):

        self.passengers = self.passengers + 1

    def remove_passenger(self):
    
        self.passengers = self.passengers - 1

    def update_floor(self):

        if self.floor in self.stops:
            self.remove_stop(self.floor)
        else:
            self.floor = self.floor + self.direction
    