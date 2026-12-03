from elevator import Elevator

class System:

    def __init__(self, capacity, num_floors, num_elevators):

        self.elevators = []

        for i in range(0, num_elevators):
            elevator = Elevator(i, capacity, 1, num_floors)
            self.elevators.append(elevator)

    def update(self):

        for e in self.elevators:
            e.update_floor()
