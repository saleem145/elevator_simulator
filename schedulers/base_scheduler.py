from abc import ABC, abstractmethod


class BaseScheduler(ABC):

    def __init__(self, elevators):
        self.elevators = elevators

    @abstractmethod
    def select_elevator(self, passenger):
        pass


