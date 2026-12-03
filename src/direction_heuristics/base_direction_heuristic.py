from abc import ABC, abstractmethod


class BaseDirectionHeuristic(ABC):

    def __init__(self, elevator):
        self.elevator = elevator

    @abstractmethod
    def compute_direction(self):
        pass
