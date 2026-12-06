from abc import abstractmethod

from .base_scheduler import BaseScheduler


class CostBasedScheduler(BaseScheduler):
    """
    Abstract base class for cost-based elevator schedulers.

    A cost-based scheduler evaluates every eligible elevator
    using a numerical cost function and selects the elevator
    with the lowest cost.

    Subclasses must implement:

        cost(elevator, passenger)

    The shared select_elevator() implementation handles:
      - Elevator eligibility.
      - Cost evaluation.
      - Minimum-cost selection.
      - Tie-breaking.
      - Error handling.

    Ties are resolved using the order returned by
    System.eligible_elevators().

    The scheduler does not modify elevator state.
    System is responsible for registering passengers.
    """

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    @abstractmethod
    def cost(self, elevator, passenger):
        """
        Calculate the cost of assigning a passenger
        to a particular elevator at the current time.

        Args:
            elevator:
                Eligible elevator being evaluated.

            passenger:
                Passenger requesting transportation.

        Returns:
            Numeric cost of assigning the passenger
            to the elevator.

        Lower costs indicate preferred assignments.

        Subclasses must implement this method.
        """
        pass  # pragma: no cover

    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the eligible elevator with the minimum cost.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            Eligible Elevator object with the lowest cost.

        Raises:
            ValueError:
                If no eligible elevators are available.

        Selection procedure:

          1. Retrieve eligible elevators from System.
          2. Verify that at least one elevator is eligible.
          3. Retrieve the current simulation time.
          4. Evaluate the cost of each eligible elevator.
          5. Select the elevator with the minimum cost.
          6. Return the selected elevator.

        Ties are resolved using eligible elevator order.
        """

        # Retrieve eligible elevators.
        eligible = self.system.eligible_elevators(passenger)

        if not eligible:
            raise ValueError(
                "No eligible elevators available"
            )

        # Select the elevator minimizing the cost.
        return min(
            eligible,
            key=lambda elevator: self.cost(
                elevator,
                passenger,
            )
        )
