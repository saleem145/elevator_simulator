from abc import ABC, abstractmethod


class Scheduler(ABC):

    def __init__(self, elevators):
        self.elevators = elevators

    @abstractmethod
    def select_elevator(self, passenger):
        pass


class RoundRobinScheduler(Scheduler):

    def __init__(self, elevators):
        super().__init__(elevators)
        self.next_elevator = 0

    def select_elevator(self, passenger):

        elevator = self.elevators[self.next_elevator]

        self.next_elevator = (
            self.next_elevator + 1
        ) % len(self.elevators)

        return elevator
