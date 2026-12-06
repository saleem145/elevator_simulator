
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
      - A list of scheduler names.
      - A corresponding list of numerical weights.

    Scheduler classes are retrieved using get_schedulers()
    and instantiated without a System reference.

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
                List of strings identifying cost-based
                scheduling algorithms.

            weights:
                List of numerical weights corresponding
                to the scheduler names.

        Raises:
            ValueError:
                If:
                  - No schedulers are supplied.
                  - Scheduler and weight counts differ.
                  - A scheduler name is unsupported.
                  - A weight is negative or nonfinite.

            TypeError:
                If:
                  - A scheduler is not cost-based.
                  - A weight is not numeric.

        Notes:
            System is not supplied during construction.

            Component schedulers are instantiated
            independently and attached to System later.

            Component schedulers only provide cost()
            calculations. They do not independently
            select elevators.
        """

        # Initialize BaseScheduler through
        # CostBasedScheduler.
        #
        # BaseScheduler initializes self.system = None.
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
        # Resolve scheduler names
        # ----------------------------------------------------

        # Import locally to avoid circular imports.
        #
        # src.schedulers.__init__ imports concrete
        # scheduler classes.
        #
        # Importing get_schedulers() inside this method
        # ensures the registry is initialized before
        # the lookup occurs.
        from . import get_schedulers

        scheduler_classes = get_schedulers(schedulers)

        # ----------------------------------------------------
        # Validate scheduler classes
        # ----------------------------------------------------

        for name, scheduler_class in zip(
            schedulers,
            scheduler_classes
        ):

            # Reject unknown scheduler names.
            if scheduler_class is None:
                raise ValueError(
                    f"Unknown scheduler: {name}"
                )

            # Every component must be cost-based.
            #
            # RoundRobinScheduler and
            # LeastRecentlyAssignedScheduler are not
            # cost-based and cannot be combined directly.
            if not issubclass(
                scheduler_class,
                CostBasedScheduler
            ):
                raise TypeError(
                    f"Scheduler is not cost-based: {name}"
                )

            # Prevent recursive weighted schedulers.
            #
            # A weighted scheduler cannot contain another
            # WeightedCostBasedScheduler through the
            # name-based registry.
            if scheduler_class is WeightedCostBasedScheduler:
                raise ValueError(
                    "WeightedCostBasedScheduler cannot "
                    "contain itself"
                )

        # ----------------------------------------------------
        # Store scheduler names
        # ----------------------------------------------------

        # Preserve the original scheduler order.
        #
        # This order determines which weight applies
        # to which component scheduler.
        self.scheduler_names = list(schedulers)

        # ----------------------------------------------------
        # Instantiate component schedulers
        # ----------------------------------------------------

        # Each component is constructed without System.
        #
        # System will be attached later through
        # set_system().
        self.schedulers = [
            scheduler_class()
            for scheduler_class in scheduler_classes
        ]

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
        propagate the reference to all component schedulers.

        Args:
            system:
                System instance managing the elevators.

        Raises:
            ValueError:
                If the scheduler is already attached
                to a different System.

        Notes:
            Repeated attachment to the same System
            is allowed and does not reset scheduler state.

            Every component scheduler receives the
            same System reference.

            This allows components to access:
              - System.elevators
              - System.current_time
              - System.eligible_elevators()
        """

        # ----------------------------------------------------
        # Handle repeated attachment
        # ----------------------------------------------------

        # Avoid resetting or reattaching components
        # when the scheduler is already associated
        # with the same System.
        if self.system is system and system is not None:
            return

        # ----------------------------------------------------
        # Attach System to weighted scheduler
        # ----------------------------------------------------

        # BaseScheduler.set_system() validates that
        # the scheduler is not attached to a
        # different System instance.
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
            instances are preserved.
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

            # Reject nonnumeric values and booleans.
            #
            # bool inherits from int in Python, so it
            # must be rejected explicitly.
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

        # Replace weights only after all values
        # have passed validation.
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
            Weighted total cost for assigning the
            passenger to the elevator.

        Calculation:

            total_cost = 0

            for each component scheduler:
                total_cost += weight * component_cost

        Notes:
            Every component evaluates the same elevator
            and passenger.

            Component schedulers do not independently
            select elevators.

            Components with zero weight are skipped.

            Elevator selection is performed by the
            inherited CostBasedScheduler.select_elevator().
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

            # Calculate the component cost.
            component_cost = scheduler.cost(
                elevator,
                passenger
            )

            # Add the weighted contribution.
            total_cost += (
                weight * component_cost
            )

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

        Each component scheduler is responsible for
        resetting its own internal state.

        The following are preserved:
          - System reference.
          - Scheduler names.
          - Component scheduler instances.
          - Configured weights.

        This supports repeated simulations with
        different weight configurations.
        """

        for scheduler in self.schedulers:
            scheduler.reset()
