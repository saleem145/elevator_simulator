from .round_robin_scheduler import RoundRobinScheduler
from .estimated_wait_time_scheduler import EstimatedWaitTimeScheduler

def get_scheduler(scheduler):
    """
    Return the scheduler class corresponding to a given name.

    This function acts as a registry for the available
    elevator scheduling algorithms.

    It allows the simulation to select a scheduling algorithm
    by name without importing the implementation directly.

    Args:
        scheduler: String identifying the scheduling algorithm.

    Returns:
        The corresponding scheduler class if recognized.
        None if the scheduler name is not supported.

    Supported schedulers:
        - round_robin_scheduler: Assigns passengers to elevators
          sequentially in a circular order.
        - estimated_wait_time_scheduler: Assigns passengers to elevators
          based on estimate wait time.

    Additional scheduling algorithms can be registered here
    as they are implemented.
    """

    # Round-robin scheduling assigns passenger requests
    # to elevators in a fixed, repeating sequence.
    if scheduler == "round_robin_scheduler":
        return RoundRobinScheduler

    # Estimated-wait-time scheduling assigns passenger requests
    # to elevators based on estimated wait time.
    if scheduler == "estimated_wait_time_scheduler":
        return EstimatedWaitTimeScheduler

    # Return None when the requested scheduler is unknown.
    #
    # The System constructor is responsible for detecting
    # this condition and raising an appropriate exception.
    return None
