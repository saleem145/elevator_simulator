from .round_robin_scheduler import RoundRobinScheduler
from .least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler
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

        least_recently_assigned_scheduler:
            Selects the eligible elevator that was
            assigned a passenger least recently.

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

        passenger_count_waiting_scheduler:
            Minimizes the number of passengers
            currently waiting for pickup.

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
    # Least-recently-assigned scheduling
    # ----------------------------------------------------

    if scheduler == "least_recently_assigned_scheduler":
        return LeastRecentlyAssignedScheduler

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
            "passenger_count_onboard_scheduler",
            "passenger_count_waiting_scheduler"
        ])

    Returns:

        [
            RoundRobinScheduler,
            PassengerCountOnboardScheduler,
            PassengerCountWaitingScheduler
        ]

    Notes:
        The function preserves input order.

        It does not instantiate schedulers.

        Scheduler instances are created separately
        by the caller.
    """

    return [
        get_scheduler(scheduler)
        for scheduler in schedulers
    ]
