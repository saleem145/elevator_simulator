from .round_robin_scheduler import RoundRobinScheduler
from .oldest_outstanding_request_scheduler import (
    OldestOutstandingRequestScheduler
)
from .estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)
from .estimated_max_wait_time_scheduler import (
    EstimatedMaxWaitTimeScheduler
)
from .estimated_total_wait_time_scheduler import (
    EstimatedTotalWaitTimeScheduler
)
from .estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)
from .estimated_total_time_scheduler import (
    EstimatedTotalTimeScheduler
)
from .passenger_count_onboard_scheduler import (
    PassengerCountOnboardScheduler
)
from .passenger_count_waiting_scheduler import (
    PassengerCountWaitingScheduler
)
from .passenger_count_total_scheduler import (
    PassengerCountTotalScheduler
)
from .fairness_boarding_order_scheduler import (
    FairnessBoardingOrderScheduler
)
from .random_scheduler import (
    RandomScheduler
)


# ========================================================
# Scheduler registry
# ========================================================

def get_scheduler(scheduler):
    """
    Return the scheduler class corresponding to a name.

    This function acts as a registry for the available
    elevator scheduling algorithms.

    It allows the simulation to select a scheduler
    by name without importing its implementation.

    Args:
        scheduler:
            String identifying the scheduling algorithm.

    Returns:
        Corresponding scheduler class if recognized.
        None if the scheduler name is unsupported.

    Supported schedulers:

        round_robin_scheduler:
            Assigns requests sequentially among
            eligible elevators.

        oldest_outstanding_request_scheduler:
            Selects the eligible elevator whose newest
            outstanding passenger request is oldest.

            The scheduler examines:
              - Waiting upward passengers.
              - Waiting downward passengers.
              - Onboard upward passengers.
              - Onboard downward passengers.

            For each elevator, it finds the maximum
            request timestamp among all outstanding
            passengers.

            Cost:
                latest_request_time - current_time

            An elevator with no outstanding passengers
            receives a cost of negative infinity.

            This ensures empty elevators are preferred.

            The scheduler does not maintain historical
            assignment counters or timestamps.

            Completed passengers are excluded.

        estimated_wait_time_scheduler:
            Minimizes estimated pickup waiting time
            for the incoming passenger.

        estimated_travel_time_scheduler:
            Minimizes estimated travel time after
            pickup, including intermediate stops.

        estimated_total_time_scheduler:
            Minimizes estimated waiting time plus
            estimated travel time.

        estimated_max_wait_time_scheduler:
            Minimizes the maximum elapsed waiting
            time among existing waiting passengers.

        estimated_total_wait_time_scheduler:
            Minimizes the sum of elapsed waiting
            times among existing waiting passengers.

        passenger_count_onboard_scheduler:
            Minimizes the number of passengers
            currently onboard an elevator.

            Supports optional normalization by
            elevator capacity.

            Normalized cost:
                onboard_count / capacity

        passenger_count_waiting_scheduler:
            Minimizes the number of passengers
            currently waiting for pickup.

            Supports optional normalization by
            elevator capacity.

            Normalized cost:
                waiting_count / capacity

        passenger_count_total_scheduler:
            Minimizes the total number of passengers
            assigned to an elevator.

            Includes:
              - Passengers currently onboard.
              - Passengers waiting for pickup.

            Supports optional normalization by
            elevator capacity.

            Normalized cost:
                (onboard_count + waiting_count) / capacity

            Without normalization:
                onboard_count + waiting_count

            Normalization is enabled by default.

        fairness_boarding_order_scheduler:
            Encourages boarding-order fairness by
            favoring elevators where fewer existing
            waiting passengers would board after
            the incoming passenger.

            Cost:
                passengers_after / (waiting_count + 1)

            The scheduler considers:
              - Current elevator floor.
              - Current elevator direction.
              - Incoming passenger pickup floor.
              - Incoming passenger requested direction.
              - Existing upward waiting passengers.
              - Existing downward waiting passengers.

            Boarding order is approximated using
            directional sweeps.

            A lower cost is preferred.

            The scheduler does not enforce strict
            first-come, first-served scheduling.

        random_scheduler:
            Assigns passengers randomly among
            eligible elevators.

            Each eligible elevator receives an
            independently generated random cost.

            Cost:
                random.uniform(0, 1)

            The elevator with the lowest random
            cost is selected.

            Each eligible elevator has an equal
            probability of selection.

            An optional seed allows reproducible
            random sequences.

            The scheduler maintains its own random
            number generator rather than using
            Python's global random state.

            Reset restores the random sequence
            when a fixed seed is provided.

            This scheduler is useful as a baseline
            for comparing other scheduling algorithms.

    All schedulers inherit from BaseScheduler.

    Cost-based schedulers inherit their shared
    select_elevator() implementation from
    CostBasedScheduler.

    Scheduler instances are constructed without
    a System reference.

    System is attached separately using set_system().

    This supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.
    """

    # ----------------------------------------------------
    # Round-robin scheduling
    # ----------------------------------------------------

    if scheduler == "round_robin_scheduler":
        return RoundRobinScheduler

    # ----------------------------------------------------
    # Oldest outstanding request scheduling
    # ----------------------------------------------------

    if scheduler == "oldest_outstanding_request_scheduler":
        return OldestOutstandingRequestScheduler

    # ----------------------------------------------------
    # Estimated waiting-time scheduling
    # ----------------------------------------------------

    if scheduler == "estimated_wait_time_scheduler":
        return EstimatedWaitTimeScheduler

    # ----------------------------------------------------
    # Estimated travel-time scheduling
    # ----------------------------------------------------

    if scheduler == "estimated_travel_time_scheduler":
        return EstimatedTravelTimeScheduler

    # ----------------------------------------------------
    # Estimated total-time scheduling
    # ----------------------------------------------------

    if scheduler == "estimated_total_time_scheduler":
        return EstimatedTotalTimeScheduler

    # ----------------------------------------------------
    # Estimated maximum waiting-time scheduling
    # ----------------------------------------------------

    if scheduler == "estimated_max_wait_time_scheduler":
        return EstimatedMaxWaitTimeScheduler

    # ----------------------------------------------------
    # Estimated total waiting-time scheduling
    # ----------------------------------------------------

    if scheduler == "estimated_total_wait_time_scheduler":
        return EstimatedTotalWaitTimeScheduler

    # ----------------------------------------------------
    # Onboard passenger-count scheduling
    # ----------------------------------------------------

    if scheduler == "passenger_count_onboard_scheduler":
        return PassengerCountOnboardScheduler

    # ----------------------------------------------------
    # Waiting passenger-count scheduling
    # ----------------------------------------------------

    if scheduler == "passenger_count_waiting_scheduler":
        return PassengerCountWaitingScheduler

    # ----------------------------------------------------
    # Total passenger-count scheduling
    # ----------------------------------------------------

    if scheduler == "passenger_count_total_scheduler":
        return PassengerCountTotalScheduler

    # ----------------------------------------------------
    # Boarding-order fairness scheduling
    # ----------------------------------------------------

    if scheduler == "fairness_boarding_order_scheduler":
        return FairnessBoardingOrderScheduler

    # ----------------------------------------------------
    # Random scheduling
    # ----------------------------------------------------

    if scheduler == "random_scheduler":
        return RandomScheduler

    # ----------------------------------------------------
    # Unsupported scheduler
    # ----------------------------------------------------

    return None


# ========================================================
# Multiple scheduler lookup
# ========================================================

def get_schedulers(schedulers):
    """
    Return scheduler classes corresponding to a list
    of scheduler names.

    This function applies get_scheduler() to each
    supplied name and preserves the original order.

    Args:
        schedulers:
            List of strings identifying scheduling
            algorithms.

    Returns:
        List of scheduler classes.

        Unsupported names produce None entries.

        An empty input list produces an empty list.

    Example:

        get_schedulers([
            "round_robin_scheduler",
            "oldest_outstanding_request_scheduler",
            "passenger_count_onboard_scheduler",
            "passenger_count_waiting_scheduler",
            "passenger_count_total_scheduler",
            "fairness_boarding_order_scheduler",
            "random_scheduler"
        ])

    Returns:

        [
            RoundRobinScheduler,
            OldestOutstandingRequestScheduler,
            PassengerCountOnboardScheduler,
            PassengerCountWaitingScheduler,
            PassengerCountTotalScheduler,
            FairnessBoardingOrderScheduler,
            RandomScheduler
        ]

    Notes:
        The function preserves input order.

        It does not instantiate schedulers.

        Scheduler instances are created separately
        by the caller.

        Each scheduler can be configured independently
        before being attached to System.
    """

    return [
        get_scheduler(scheduler)
        for scheduler in schedulers
    ]
