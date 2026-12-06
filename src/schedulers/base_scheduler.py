from abc import ABC, abstractmethod


class BaseScheduler(ABC):
    """
    Abstract base class for elevator scheduling algorithms.

    A scheduler is responsible for selecting which elevator
    should serve an incoming passenger request.

    Schedulers are constructed independently of System.

    System is attached later using set_system().

    Subclasses must implement select_elevator().

    The scheduler only selects an elevator.
    System is responsible for passenger registration.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self):
        """
        Initialize the scheduler without a System.

        System is attached later using set_system().
        """

        self.system = None

    # --------------------------------------------------------
    # Attach System
    # --------------------------------------------------------

    def set_system(self, system):
        """
        Attach the scheduler to a System instance.

        Args:
            system:
                System instance managing the elevators.

        Raises:
            ValueError:
                If System is None or the scheduler is
                already attached to a different System.

        Repeated attachment to the same System is allowed.
        """

        if system is None:
            raise ValueError(
                "System cannot be None"
            )

        if self.system is system:
            return

        if self.system is not None:
            raise ValueError(
                "Scheduler is already attached to another System"
            )

        self.system = system

    # --------------------------------------------------------
    # Reset scheduler
    # --------------------------------------------------------

    def reset(self):
        """
        Reset scheduler state before another simulation.

        Stateless schedulers require no action.

        Stateful schedulers override this method.

        The System reference is preserved.
        """
        pass

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    @abstractmethod
    def select_elevator(self, passenger):
        """
        Select an eligible elevator for a passenger.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            Selected eligible Elevator object.

        Subclasses should use:

            self.system.eligible_elevators(passenger)

        to determine which elevators can serve the
        passenger without requiring a transfer.

        Passenger registration remains System's
        responsibility.
        """
        pass  # pragma: no cover
