
from .base_scheduler import BaseScheduler


class RoundRobinScheduler(BaseScheduler):
    """
    Implements round-robin elevator scheduling.

    Passenger requests are assigned to elevators sequentially
    in a fixed, circular order.

    For example, with three elevators:

        Request 1 -> Elevator 0
        Request 2 -> Elevator 1
        Request 3 -> Elevator 2
        Request 4 -> Elevator 0
        Request 5 -> Elevator 1
        ...

    The algorithm does not consider elevator position,
    direction, occupancy, or passenger destination.

    Each elevator is selected once per scheduling cycle,
    providing a simple and deterministic assignment strategy.
    """

    def __init__(self, elevators):
        """
        Initialize the round-robin scheduler.

        Args:
            elevators: Collection of Elevator objects managed
                       by the simulation system.

        The scheduler maintains an index identifying the
        elevator that will receive the next passenger request.
        """

        # Initialize the base scheduler with the elevators.
        super().__init__(elevators)

        # Start by selecting the first elevator.
        self.next_elevator = 0

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the next elevator using round-robin scheduling.

        Args:
            passenger: Passenger requesting elevator service.

        Returns:
            The next Elevator object in the round-robin sequence.

        The passenger argument is unused because round-robin
        scheduling does not consider passenger characteristics.

        The scheduler only selects an elevator. The System
        class is responsible for registering the passenger
        with the selected elevator.
        """

        # Select the elevator at the current index.
        elevator = self.elevators[self.next_elevator]

        # Advance the index to the next elevator.
        #
        # Modulo wraps the index back to zero after
        # the last elevator has been selected.
        self.next_elevator = (
            self.next_elevator + 1
        ) % len(self.elevators)

        # Return the selected elevator without modifying
        # its passenger queues.
        return elevator
