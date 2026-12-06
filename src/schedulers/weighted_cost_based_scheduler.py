import math

from .cost_based_scheduler import CostBasedScheduler


class WeightedCostBasedScheduler(CostBasedScheduler):
    """
    Combine multiple cost-based elevator schedulers
    using a weighted sum of their individual costs.

    The combined cost is:

        cost(elevator, passenger) =
            sum(
                weights[i] * schedulers[i].cost(
                    elevator,
                    passenger
                )
            )

    The constructor accepts:
      - A list of instantiated CostBasedScheduler objects.
      - A corresponding list of numerical weights.

    System is attached later using set_system().

    Elevator selection is inherited from CostBasedScheduler.

    The scheduler selects the eligible elevator with
    the smallest weighted cost.

    Weights must be finite, nonnegative numbers.
    They are not required to sum to one.

    A weight of zero disables the corresponding
    scheduler's contribution.

    The scheduler does not modify elevator state
    or passenger queues.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, schedulers, weights):
        """
        Initialize the weighted cost-based scheduler.

        Args:
            schedulers:
                List of instantiated CostBasedScheduler
                objects.

            weights:
                List of numerical weights corresponding
                to the component schedulers.

        Raises:
            ValueError:
                If:
                  - No schedulers are supplied.
                  - Scheduler and weight counts differ.
                  - A weight is negative or nonfinite.
                  - The scheduler contains itself.

            TypeError:
                If:
                  - A component is not a CostBasedScheduler.
                  - A scheduler class is supplied instead
                    of an instance.
                  - A weight is not numeric.

        Notes:
            System is not supplied during construction.

            Component scheduler objects are supplied
            by the caller rather than constructed here.

            Components only provide cost calculations.
            They do not independently select elevators.
        """

        # Initialize BaseScheduler through
        # CostBasedScheduler.
        super().__init__()

        # ----------------------------------------------------
        # Validate scheduler configuration
        # ----------------------------------------------------

        if not schedulers:
            raise ValueError(
                "At least one scheduler is required"
            )

        if len(schedulers) != len(weights):
            raise ValueError(
                "Schedulers and weights must have equal lengths"
            )

        # ----------------------------------------------------
        # Validate component schedulers
        # ----------------------------------------------------

        for scheduler in schedulers:

            if not isinstance(
                scheduler,
                CostBasedScheduler
            ):
                raise TypeError(
                    "All schedulers must be "
                    "CostBasedScheduler instances"
                )

        # ----------------------------------------------------
        # Store component schedulers
        # ----------------------------------------------------

        # Preserve component object identity and order.
        #
        # Copy the list so that modifying the caller's
        # list does not modify this scheduler.
        self.schedulers = list(schedulers)

        # ----------------------------------------------------
        # Configure weights
        # ----------------------------------------------------

        self.set_weights(weights)

    # --------------------------------------------------------
    # Attach System
    # --------------------------------------------------------

    def set_system(self, system):
        """
        Attach System to the weighted scheduler and
        propagate it to all component schedulers.

        Args:
            system:
                System instance managing the elevators.

        Raises:
            ValueError:
                If the weighted scheduler or any component
                is already attached to another System.

        Notes:
            Repeated attachment to the same System
            is allowed without resetting scheduler state.

            Every component receives the same System
            reference.

            Components can access:
              - System.elevators
              - System.current_time
              - System.eligible_elevators()
        """

        # ----------------------------------------------------
        # Handle repeated attachment
        # ----------------------------------------------------

        if self.system is system and system is not None:
            return

        # ----------------------------------------------------
        # Validate component attachments
        # ----------------------------------------------------

        # Check all components before attaching anything,
        # avoiding partial attachment when a component
        # already belongs to another System.
        for scheduler in self.schedulers:

            if (
                scheduler.system is not None
                and scheduler.system is not system
            ):
                raise ValueError(
                    "Component scheduler is already "
                    "attached to another System"
                )

        # ----------------------------------------------------
        # Attach System to weighted scheduler
        # ----------------------------------------------------

        super().set_system(system)

        # ----------------------------------------------------
        # Attach System to component schedulers
        # ----------------------------------------------------

        for scheduler in self.schedulers:
            scheduler.set_system(system)

    # --------------------------------------------------------
    # Configure weights
    # --------------------------------------------------------

    def set_weights(self, weights):
        """
        Update the weights used to combine scheduler costs.

        Args:
            weights:
                List of finite, nonnegative numerical weights.

        Raises:
            ValueError:
                If:
                  - The number of weights is incorrect.
                  - A weight is negative.
                  - A weight is NaN or infinite.

            TypeError:
                If a weight is not numeric.

        Notes:
            Weights are not required to sum to one.

            A weight of zero disables the corresponding
            component scheduler.

            Weights can be changed between simulation runs
            without reconstructing the scheduler.

            The System reference and component scheduler
            objects are preserved.
        """

        # ----------------------------------------------------
        # Validate weight count
        # ----------------------------------------------------

        if len(weights) != len(self.schedulers):
            raise ValueError(
                "Number of weights must match "
                "number of schedulers"
            )

        # ----------------------------------------------------
        # Validate individual weights
        # ----------------------------------------------------

        validated_weights = []

        for weight in weights:

            # Reject booleans and nonnumeric values.
            if (
                isinstance(weight, bool)
                or not isinstance(weight, (int, float))
            ):
                raise TypeError(
                    "Weights must be numeric"
                )

            # Reject negative and nonfinite weights.
            if (
                not math.isfinite(weight)
                or weight < 0
            ):
                raise ValueError(
                    "Weights must be finite and nonnegative"
                )

            validated_weights.append(weight)

        # ----------------------------------------------------
        # Store weights
        # ----------------------------------------------------

        # Update only after every weight passes validation.
        self.weights = validated_weights

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Calculate the weighted sum of component costs.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Passenger requesting transportation.

        Returns:
            Weighted total assignment cost.

        Notes:
            Every component evaluates the same elevator
            and passenger.

            Components with zero weight are skipped.

            Component schedulers do not independently
            select elevators.

            Elevator selection is inherited from
            CostBasedScheduler.select_elevator().
        """

        total_cost = 0.0

        # ----------------------------------------------------
        # Evaluate component costs
        # ----------------------------------------------------

        for scheduler, weight in zip(
            self.schedulers,
            self.weights
        ):

            # Skip disabled components.
            if weight == 0:
                continue

            component_cost = scheduler.cost(
                elevator,
                passenger
            )

            total_cost += weight * component_cost

        return total_cost

    # --------------------------------------------------------
    # Reset scheduler
    # --------------------------------------------------------

    def reset(self):
        """
        Reset all component schedulers before another
        simulation run.

        The weighted scheduler itself maintains no
        simulation-specific assignment history.

        Each component is responsible for resetting
        its own internal state.

        Preserves:
          - System reference.
          - Component scheduler objects.
          - Configured weights.

        This supports repeated simulations with
        different weight configurations.
        """

        for scheduler in self.schedulers:
            scheduler.reset()
