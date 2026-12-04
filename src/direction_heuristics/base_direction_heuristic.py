from abc import ABC, abstractmethod

class BaseDirectionHeuristic(ABC):
    """
    Abstract base class for elevator direction heuristics.

    A direction heuristic determines which direction an
    elevator should travel based on its current state.

    Each heuristic is associated with a specific elevator
    and can inspect:
      - Current floor and direction of travel.
      - Passengers waiting at different floors.
      - Passengers currently onboard.
      - Passenger destinations and pickup locations.

    Different direction-selection algorithms can be
    implemented by subclassing BaseDirectionHeuristic
    and overriding compute_direction().

    Examples include:
      - Nearest-request heuristic.
      - Directional-persistence heuristic.
      - Directional-sweep heuristic.

    The heuristic only determines the desired direction.
    The Elevator class is responsible for applying that
    direction and performing the actual movement.
    """

    def __init__(self, elevator):
        """
        Initialize the direction heuristic.

        Args:
            elevator: Elevator object associated with
                      this heuristic.

        The heuristic retains a reference to the elevator,
        allowing it to inspect the elevator's current state
        when computing its direction.
        """

        self.elevator = elevator

    # --------------------------------------------------------
    # Direction selection
    # --------------------------------------------------------

    @abstractmethod
    def compute_direction(self):
        """
        Determine the elevator's next direction of travel.

        Returns:
            One of the elevator's direction constants:
              - Elevator.UP (1)
              - Elevator.DOWN (-1)
              - Elevator.IDLE (0)

        Subclasses must implement this method according
        to their direction-selection strategy.

        This method should not directly move the elevator
        or modify its direction. It should only return
        the selected direction.

        The Elevator class calls this method and applies
        the result using set_direction().
        """

        pass  # pragma: no cover
