from abc import ABC, abstractmethod

class BaseScheduler(ABC):
    """
    Abstract base class for elevator scheduling algorithms.

    A scheduler is responsible for selecting which elevator
    should serve an incoming passenger request.

    The scheduler has access to all elevators in the system
    and may inspect their state when making assignments.

    Different scheduling algorithms can be implemented by
    subclassing BaseScheduler and overriding select_elevator().

    Examples include:
      - Round-robin scheduling.
      - Nearest-elevator scheduling.
      - Least-loaded elevator scheduling.

    The scheduler only selects an elevator. The System class
    is responsible for registering the passenger with the
    selected elevator.
    """

    def __init__(self, elevators):
        """
        Initialize the scheduler.

        Args:
            elevators: Collection of Elevator objects managed
                       by the simulation system.

        The scheduler retains a reference to the elevators,
        allowing it to inspect their current positions,
        directions, occupancy, and waiting passengers.
        """

        self.elevators = elevators

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    @abstractmethod
    def select_elevator(self, passenger):
        """
        Select an elevator to serve a passenger request.

        Args:
            passenger: Passenger object containing the
                       pickup floor, destination floor,
                       and request time.

        Returns:
            The Elevator object selected to serve the passenger.

        Subclasses must implement this method according
        to their scheduling strategy.

        This method should not register the passenger with
        the elevator. Registration is handled by System.
        """

        pass  # pragma: no cover
