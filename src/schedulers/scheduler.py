from .round_robin_scheduler import RoundRobinScheduler
from .estimated_wait_time_scheduler import EstimatedWaitTimeScheduler
from .estimated_max_wait_time_scheduler import EstimatedMaxWaitTimeScheduler
from .estimated_total_wait_time_scheduler import EstimatedTotalWaitTimeScheduler
from .estimated_travel_time_scheduler import EstimatedTravelTimeScheduler
from .estimated_total_time_scheduler import EstimatedTotalTimeScheduler
from .onboard_passenger_count_scheduler import OnboardPassengerCountScheduler
from .waiting_passenger_count_scheduler import WaitingPassengerCountScheduler
from .least_recently_assigned_scheduler import LeastRecentlyAssignedScheduler


# --------------------------------------------------------
# Scheduler registry
# --------------------------------------------------------

def get_scheduler(scheduler):
    """
    Return the scheduler class corresponding to a given name.

    This function acts as a registry for the available
    elevator scheduling algorithms.

    It allows the simulation to select a scheduling
    algorithm by name without importing its implementation
    directly.

    Args:
        scheduler:
            String identifying the scheduling algorithm.

    Returns:
        The corresponding scheduler class if recognized.
        None if the scheduler name is not supported.

    Supported schedulers:

        - round_robin_scheduler:
            Assigns passengers to the next eligible elevator
            in a fixed, circular order.

        - least_recently_assigned_scheduler:
            Assigns passengers to the eligible elevator
            that was assigned a passenger least recently.

        - estimated_wait_time_scheduler:
            Assigns passengers to the eligible elevator
            with the smallest estimated pickup waiting time
            for the incoming passenger.

        - estimated_travel_time_scheduler:
            Assigns passengers to the eligible elevator
            with the shortest estimated travel time.

            Travel time includes:
              - Direct travel distance.
              - Estimated intermediate stops.

            Pickup waiting time is not considered.

        - estimated_total_time_scheduler:
            Assigns passengers to the eligible elevator
            with the smallest estimated total passenger time.

            Total time includes:
              - Estimated waiting time until pickup.
              - Estimated travel time after pickup.

            The scheduler reuses the estimation methods
            from EstimatedWaitTimeScheduler and
            EstimatedTravelTimeScheduler.

        - estimated_max_wait_time_scheduler:
            Assigns passengers to the eligible elevator
            with the smallest maximum elapsed waiting time
            among its existing waiting passengers.

            For each waiting passenger:

                waiting_time =
                    current_time - request_time

            The cost is the maximum elapsed waiting time
            across both waiting directions.

            An elevator with no waiting passengers
            has a cost of zero.

        - estimated_total_wait_time_scheduler:
            Assigns passengers to the eligible elevator
            with the smallest total accumulated waiting
            time among its existing waiting passengers.

            For each waiting passenger:

                waiting_time =
                    current_time - request_time

            The cost is the sum of elapsed waiting times
            across all waiting passengers in both directions.

            Each passenger contributes independently,
            even when multiple passengers are waiting
            at the same floor.

            An elevator with no waiting passengers
            has a cost of zero.

            The current simulation time is obtained
            from System.current_time.

        - onboard_passenger_count_scheduler:
            Assigns passengers to the eligible elevator
            with the fewest passengers currently onboard.

            The cost is:

                cost = number of onboard passengers

            The count includes passengers travelling
            in either direction.

            Passengers waiting to board are excluded.

            Elevator occupancy is obtained using
            Elevator.travelling_passenger_count().

        - waiting_passenger_count_scheduler:
            Assigns passengers to the eligible elevator
            with the fewest passengers currently waiting
            for pickup.

            The cost is:

                cost = number of waiting passengers

            The count includes:
              - Passengers waiting to travel upward.
              - Passengers waiting to travel downward.

            Passengers already onboard are excluded.

            The waiting passenger count is obtained using
            Elevator.waiting_passenger_count().

    All schedulers receive a System instance during
    initialization and use System.eligible_elevators()
    to determine which elevators can serve a passenger.

    Cost-based schedulers inherit their common
    select_elevator() implementation from CostBasedScheduler.

    This supports:
      - Identical elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    Additional scheduling algorithms can be registered
    here as they are implemented.
    """

    # --------------------------------------------------------
    # Round-robin scheduling
    # --------------------------------------------------------

    # Select the next eligible elevator in circular order,
    # skipping elevators that cannot serve the passenger.
    if scheduler == "round_robin_scheduler":
        return RoundRobinScheduler

    # --------------------------------------------------------
    # Least-recently-assigned scheduling
    # --------------------------------------------------------

    # Select the eligible elevator that has gone the
    # longest without receiving a passenger assignment.
    if scheduler == "least_recently_assigned_scheduler":
        return LeastRecentlyAssignedScheduler

    # --------------------------------------------------------
    # Estimated-wait-time scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # estimated pickup waiting time for the new passenger.
    if scheduler == "estimated_wait_time_scheduler":
        return EstimatedWaitTimeScheduler

    # --------------------------------------------------------
    # Estimated-travel-time scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # estimated passenger travel time.
    #
    # The estimate includes:
    #   - Direct travel distance.
    #   - Estimated intermediate stops.
    #
    # Pickup waiting time is not considered.
    if scheduler == "estimated_travel_time_scheduler":
        return EstimatedTravelTimeScheduler

    # --------------------------------------------------------
    # Estimated-total-time scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # estimated total passenger time.
    #
    # Total time is calculated as:
    #
    #   Estimated pickup waiting time
    #   + Estimated passenger travel time.
    #
    # The scheduler combines the estimation methods
    # provided by EstimatedWaitTimeScheduler and
    # EstimatedTravelTimeScheduler.
    if scheduler == "estimated_total_time_scheduler":
        return EstimatedTotalTimeScheduler

    # --------------------------------------------------------
    # Estimated-maximum-wait-time scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # maximum elapsed waiting time among passengers
    # already assigned to that elevator.
    #
    # For each existing waiting passenger:
    #
    #   elapsed_wait =
    #       System.current_time - passenger.request_time
    #
    # The scheduler calculates the maximum elapsed
    # waiting time across both waiting directions.
    #
    # An elevator with no waiting passengers receives
    # a cost of zero.
    #
    # Elevator selection is inherited from
    # CostBasedScheduler.
    if scheduler == "estimated_max_wait_time_scheduler":
        return EstimatedMaxWaitTimeScheduler

    # --------------------------------------------------------
    # Estimated-total-wait-time scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # total accumulated waiting time among passengers
    # already assigned to that elevator.
    #
    # For each existing waiting passenger:
    #
    #   elapsed_wait =
    #       System.current_time - passenger.request_time
    #
    # The scheduler sums elapsed waiting times across
    # all passengers in waiting_up and waiting_down.
    #
    # Each passenger contributes independently.
    #
    # An elevator with no waiting passengers receives
    # a cost of zero.
    #
    # Elevator selection is inherited from
    # CostBasedScheduler.
    if scheduler == "estimated_total_wait_time_scheduler":
        return EstimatedTotalWaitTimeScheduler

    # --------------------------------------------------------
    # Onboard-passenger-count scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # number of passengers currently onboard.
    #
    # The cost is:
    #
    #   cost = elevator.travelling_passenger_count()
    #
    # This includes passengers travelling in both
    # upward and downward directions.
    #
    # Passengers assigned to the elevator but still
    # waiting for pickup are not counted.
    #
    # Elevator selection is inherited from
    # CostBasedScheduler.
    if scheduler == "onboard_passenger_count_scheduler":
        return OnboardPassengerCountScheduler

    # --------------------------------------------------------
    # Waiting-passenger-count scheduling
    # --------------------------------------------------------

    # Select the eligible elevator with the smallest
    # number of passengers currently waiting for pickup.
    #
    # The cost is:
    #
    #   cost = elevator.waiting_passenger_count()
    #
    # This includes passengers waiting in both
    # upward and downward directions.
    #
    # Passengers already onboard are not counted.
    #
    # Elevator selection is inherited from
    # CostBasedScheduler.
    if scheduler == "waiting_passenger_count_scheduler":
        return WaitingPassengerCountScheduler

    # --------------------------------------------------------
    # Unsupported scheduler
    # --------------------------------------------------------

    # Return None when the scheduler name is not recognized.
    #
    # System.__init__() is responsible for detecting this
    # condition and raising an appropriate exception.
    return None


# --------------------------------------------------------
# Multiple scheduler lookup
# --------------------------------------------------------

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

        Unsupported names produce None entries,
        consistent with get_scheduler().

        An empty input list produces an empty list.

    Examples:
        get_schedulers([
            "round_robin_scheduler",
            "estimated_wait_time_scheduler"
        ])

        Returns:
            [
                RoundRobinScheduler,
                EstimatedWaitTimeScheduler
            ]

    Notes:
        The function does not instantiate schedulers.

        Scheduler instances are created by System
        using the returned classes.
    """

    return [
        get_scheduler(scheduler)
        for scheduler in schedulers
    ]
