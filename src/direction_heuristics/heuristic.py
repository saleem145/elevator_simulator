from .nearest_request_heuristic import NearestRequestHeuristic
from .longest_waiting_passenger_heuristic import LongestWaitingPassengerHeuristic

def get_heuristic(heuristic):
    """
    Return the direction heuristic class corresponding
    to a given name.

    This function acts as a registry for the available
    elevator direction-selection heuristics.

    It allows the simulation to select a heuristic by name
    without importing the implementation directly.

    Args:
        heuristic: String identifying the direction heuristic.

    Returns:
        The corresponding heuristic class if recognized.
        None if the heuristic name is not supported.

    Supported heuristics:
        - nearest_request_heuristic:
          Selects the elevator's direction based on the
          nearest waiting request, while considering its
          current direction of travel.
        - longest_waiting_passenger_heuristic:
          Selects the elevator's direction based on the
          location of the longest waiting passenger.

    Additional direction heuristics can be registered here
    as they are implemented.
    """

    # Resolve the nearest-request heuristic.
    #
    # This heuristic determines the elevator's direction
    # using its current position, direction, and waiting
    # passenger requests.
    if heuristic == "nearest_request_heuristic":
        return NearestRequestHeuristic

    # Resolve the longest-waiting-passenger heuristic.
    #
    # This heuristic determines the elevator's direction
    # using its current position, direction, and the longer
    # waiting passenger.
    if heuristic == "longest_waiting_passenger_heuristic":
        return LongestWaitingPassengerHeuristic

    # Return None if the requested heuristic is unknown.
    #
    # The Elevator constructor is responsible for detecting
    # this condition and raising an appropriate exception.
    return None
