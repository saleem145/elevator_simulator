from .round_robin_scheduler import RoundRobinScheduler
from .estimated_wait_time_scheduler import EstimatedWaitTimeScheduler
from .estimated_travel_time_scheduler import EstimatedTravelTimeScheduler
from .estimated_total_time_scheduler import EstimatedTotalTimeScheduler
from .least_recently_assigned_scheduler import LeastRecentlyAssignedScheduler


def get_scheduler(scheduler):
    """
    Return the scheduler class corresponding to a given name.

    This function acts as a registry for the available
    elevator scheduling algorithms.

    It allows the simulation to select a scheduling algorithm
    by name without importing the implementation directly.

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
            with the smallest estimated pickup waiting time.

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

    All schedulers receive a System instance during
    initialization and use System.eligible_elevators()
    to determine which elevators can serve a passenger.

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
    # estimated passenger pickup waiting time.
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
    #   + Estimated passenger travel time
    #
    # The scheduler combines the estimation methods
    # provided by EstimatedWaitTimeScheduler and
    # EstimatedTravelTimeScheduler.
    if scheduler == "estimated_total_time_scheduler":
        return EstimatedTotalTimeScheduler

    # --------------------------------------------------------
    # Unsupported scheduler
    # --------------------------------------------------------

    # Return None when the scheduler name is not recognized.
    #
    # System.__init__() is responsible for detecting this
    # condition and raising an appropriate exception.
    return None
