from abc import ABC, abstractmethod


class BaseScheduler(ABC):
    """
    Abstract base class for elevator scheduling algorithms.

    A scheduler is responsible for selecting which elevator
    should serve an incoming passenger request.

    The scheduler has access to the System instance and
    can inspect its elevators and their current state.

    The System class determines which elevators are eligible
    to serve a passenger without requiring a transfer.

    Different scheduling algorithms can be implemented by
    subclassing BaseScheduler and overriding select_elevator().

    Examples include:
      - Round-robin scheduling.
      - Estimated-wait-time scheduling.
      - Nearest-elevator scheduling.

    The scheduler only selects an elevator.
    System is responsible for registering the passenger
    with the selected elevator.
    """

    def __init__(self, system):
        """
        Initialize the scheduler.

        Args:
            system:
                System instance managing the elevator simulation.

        The scheduler retains a reference to System,
        allowing it to access:
          - All elevators.
          - Eligible elevators for a passenger.
          - Elevator positions, directions, and occupancy.
        """

        self.system = system


    # --------------------------------------------------------
    # Reset scheduler
    # --------------------------------------------------------

    def reset(self):
        """
        Reset scheduler state before another simulation.

        Stateless schedulers require no action.
        """
        pass


    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    @abstractmethod
    def select_elevator(self, passenger):
        """
        Select an eligible elevator to serve a passenger.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            An eligible Elevator object selected according
            to the scheduling algorithm.

        Subclasses should use:

            self.system.eligible_elevators(passenger)

        to obtain elevators capable of completing the
        passenger's journey without a transfer.

        This method should not register the passenger
        with the selected elevator.

        Registration remains the responsibility of System.
        """

        pass  # pragma: no cover