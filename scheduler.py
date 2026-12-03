from abc import ABC, abstractmethod

from passenger import Passenger
from system import System

class Scheduler(ABC):

    def __init__(self, system):
        self.system = system

    @abstractmethod
    def schedule(self, passenger):
        pass

    def update(self):
        self.system.update()

class RoundRobinScheduler(Scheduler):

    def __init__(self, system):
        super().__init__(system)
        self.n = 0

    def schedule(self, passenger):
        passenger.elevator = self.n
        self.n = (self.n + 1) %  