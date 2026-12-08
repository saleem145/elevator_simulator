import random

from .cost_based_scheduler import CostBasedScheduler


class RandomScheduler(CostBasedScheduler):
    """
    Assign passengers randomly among eligible elevators.

    The scheduler generates a random cost for each
    eligible elevator.

    The elevator with the smallest random cost
    is selected by CostBasedScheduler.select_elevator().

    Cost function:

        cost = random.uniform(0, 1)

    Each eligible elevator has an equal probability
    of being selected.

    The scheduler supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    Elevator eligibility is determined by
    System.eligible_elevators().

    Elevator selection is inherited from
    CostBasedScheduler.

    The scheduler does not modify:
      - Elevator state.
      - Passenger queues.
      - Passenger state.

    Notes:
        Random costs are generated independently
        for each cost() invocation.

        Repeated calls to cost() for the same elevator
        and passenger may return different values.

        An optional seed allows reproducible results.

        This scheduler is intended primarily as a
        baseline for comparing scheduling algorithms.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, seed=0):
        """
        Initialize the random scheduler.

        Args:
            seed:
                Optional integer random seed.

                None (default):
                    Use nondeterministic initialization.

                Integer:
                    Produce reproducible random sequences.

        System is attached separately using set_system().
        """

        super().__init__()

        self.seed = seed

        # Maintain an independent random number generator
        # to avoid modifying Python's global random state.
        self.rng = random.Random(seed)

    # --------------------------------------------------------
    # Cost function
    # --------------------------------------------------------

    def cost(self, elevator, passenger):
        """
        Generate a random cost for an eligible elevator.

        Args:
            elevator:
                Elevator being evaluated.

            passenger:
                Incoming passenger request.

        Returns:
            float:
                Random value in [0, 1).

        Notes:
            Neither elevator nor passenger attributes
            are used in the cost calculation.

            Eligibility is handled by the inherited
            select_elevator() method.
        """

        return self.rng.random()

    # --------------------------------------------------------
    # Reset
    # --------------------------------------------------------

    def reset(self):
        """
        Reset the random number generator.

        When a seed was supplied, resetting reproduces
        the original random sequence.

        When seed=None, a new nondeterministic sequence
        is generated.

        The attached System reference is preserved.
        """

        super().reset()

        self.rng = random.Random(self.seed)
