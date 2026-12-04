from unittest.mock import Mock

import pytest

from src.passenger import Passenger
from src.passenger_collection import PassengerCollection
from src.direction_heuristics.base_direction_heuristic import (
    BaseDirectionHeuristic
)
from src.direction_heuristics.longest_waiting_passenger_heuristic import (
    LongestWaitingPassengerHeuristic
)


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevator():
    """
    Create a mocked elevator with real passenger collections.

    The elevator starts:
      - At floor 5.
      - In the IDLE state.
      - With no waiting passengers.

    Mocking Elevator isolates the direction-selection logic
    from elevator movement, boarding, and dropoff behavior.

    Real PassengerCollection objects are used because the
    heuristic relies on their floor-query and retrieval methods.
    """

    elevator = Mock()

    # Direction constants matching the Elevator class.
    elevator.IDLE = 0
    elevator.UP = 1
    elevator.DOWN = -1

    # Initial elevator state.
    elevator.current_floor = 5
    elevator.direction = elevator.IDLE

    # Use real passenger collections.
    elevator.waiting_up = PassengerCollection()
    elevator.waiting_down = PassengerCollection()

    # Determine waiting status from the actual collections.
    elevator.has_waiting_passengers.side_effect = lambda: (
        bool(elevator.waiting_up)
        or bool(elevator.waiting_down)
    )

    return elevator


@pytest.fixture
def heuristic(elevator):
    """
    Create a fresh LongestWaitingPassengerHeuristic
    associated with the mocked elevator.
    """

    return LongestWaitingPassengerHeuristic(elevator)


# --------------------------------------------------------
# Helper functions
# --------------------------------------------------------

def add_waiting(
    elevator,
    passenger_id,
    source,
    destination,
    request_time
):
    """
    Create a real Passenger and add it to the appropriate
    waiting collection.

    Args:
        elevator: Mocked elevator.
        passenger_id: Unique passenger identifier.
        source: Passenger pickup floor.
        destination: Passenger destination floor.
        request_time: Time when the request was made.

    Returns:
        The created Passenger object.

    Using real Passenger objects ensures that the heuristic
    reads actual request_time and source attributes rather
    than mocked values.
    """

    passenger = Passenger(
        passenger_id=passenger_id,
        source=source,
        destination=destination,
        request_time=request_time
    )

    # Add the passenger to the correct waiting collection.
    if passenger.direction == elevator.UP:
        elevator.waiting_up.add(source, passenger)
    else:
        elevator.waiting_down.add(source, passenger)

    return passenger


# --------------------------------------------------------
# Initialization
# --------------------------------------------------------

def test_initialization(heuristic, elevator):
    """
    Verify that the heuristic:
      - Inherits from BaseDirectionHeuristic.
      - Stores the original elevator reference.
    """

    assert isinstance(
        heuristic,
        BaseDirectionHeuristic
    )

    assert heuristic.elevator is elevator


# --------------------------------------------------------
# Rule 1: No waiting passengers
# --------------------------------------------------------

@pytest.mark.parametrize(
    "direction",
    [
        0,   # IDLE
        1,   # UP
        -1,  # DOWN
    ]
)
def test_no_waiting_passengers(
    heuristic,
    elevator,
    direction
):
    """
    Verify that the heuristic returns IDLE when
    no passengers are waiting.

    The result must be IDLE regardless of the
    elevator's previous direction.
    """

    elevator.direction = direction

    assert heuristic.compute_direction() == elevator.IDLE


# --------------------------------------------------------
# Rule 2: Current-floor requests
# --------------------------------------------------------

def test_current_floor_up_request(heuristic, elevator):
    """
    Verify that an UP request at the current floor
    takes priority over requests at other floors.

    The elevator starts at floor 5.
    """

    add_waiting(elevator, "P1", 5, 10, 10)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.UP


def test_current_floor_down_request(heuristic, elevator):
    """
    Verify that a DOWN request at the current floor
    is selected when no UP request exists there.
    """

    add_waiting(elevator, "P1", 5, 2, 10)
    add_waiting(elevator, "P2", 10, 15, 0)

    assert heuristic.compute_direction() == elevator.DOWN


def test_current_floor_up_priority(heuristic, elevator):
    """
    Verify that UP requests take precedence when
    passengers at the current floor want to travel
    in both directions.

    This rule applies regardless of request time.
    """

    add_waiting(elevator, "P1", 5, 10, 20)
    add_waiting(elevator, "P2", 5, 2, 0)

    # Even though P2 has waited longer, the UP request
    # at the current floor takes precedence.
    assert heuristic.compute_direction() == elevator.UP


def test_current_floor_overrides_existing_direction(
    heuristic,
    elevator
):
    """
    Verify that a request at the current floor can
    override the elevator's existing direction.

    The elevator is travelling UP, but a passenger
    at the current floor wants to travel DOWN.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 5, 2, 10)
    add_waiting(elevator, "P2", 10, 15, 0)

    assert heuristic.compute_direction() == elevator.DOWN


def test_current_floor_overrides_longest_wait(
    heuristic,
    elevator
):
    """
    Verify that current-floor priority takes precedence
    over the longest-waiting-passenger rule.

    P1 is waiting at the current floor.
    P2 has been waiting longer at another floor.

    Rule 2 must win over Rule 4.
    """

    add_waiting(elevator, "P1", 5, 10, 20)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Rule 3: Directional persistence
# --------------------------------------------------------

def test_continue_up_with_up_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling UP continues
    upward when an UP request exists at a higher floor.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 10, 15, 10)

    assert heuristic.compute_direction() == elevator.UP


def test_continue_up_with_down_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling UP continues
    upward even when the passenger ahead wants to
    travel DOWN.

    The elevator must first reach the pickup floor.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 10, 2, 10)

    assert heuristic.compute_direction() == elevator.UP


def test_continue_down_with_down_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling DOWN continues
    downward when a DOWN request exists below.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 2, 0, 10)

    assert heuristic.compute_direction() == elevator.DOWN


def test_continue_down_with_up_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling DOWN continues
    downward even when the passenger below wants
    to travel UP.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 2, 10, 10)

    assert heuristic.compute_direction() == elevator.DOWN


def test_up_persistence_over_longest_wait(
    heuristic,
    elevator
):
    """
    Verify that directional persistence takes priority
    over the longest-waiting-passenger rule.

    Elevator at floor 5, travelling UP:

      P1: Floor 10, request time 20.
      P2: Floor 2, request time 0.

    P2 has waited longer, but the elevator should
    continue UP because a request exists ahead.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 10, 15, 20)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.UP


def test_down_persistence_over_longest_wait(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling DOWN continues
    downward even when an older request exists above.

    Elevator at floor 5, travelling DOWN:

      P1: Floor 2, request time 20.
      P2: Floor 10, request time 0.

    P2 has waited longer, but Rule 3 takes precedence.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 2, 0, 20)
    add_waiting(elevator, "P2", 10, 15, 0)

    assert heuristic.compute_direction() == elevator.DOWN


# --------------------------------------------------------
# Rule 4: Longest-waiting-passenger selection
# --------------------------------------------------------

def test_idle_selects_oldest_passenger_above(
    heuristic,
    elevator
):
    """
    Verify that an IDLE elevator moves upward when
    the longest-waiting passenger is above.

    The oldest passenger is determined by the
    earliest request_time.
    """

    add_waiting(elevator, "P1", 10, 15, 0)
    add_waiting(elevator, "P2", 2, 0, 20)

    assert heuristic.compute_direction() == elevator.UP


def test_idle_selects_oldest_passenger_below(
    heuristic,
    elevator
):
    """
    Verify that an IDLE elevator moves downward when
    the longest-waiting passenger is below.
    """

    add_waiting(elevator, "P1", 2, 0, 0)
    add_waiting(elevator, "P2", 10, 15, 20)

    assert heuristic.compute_direction() == elevator.DOWN


def test_oldest_passenger_over_nearest(
    heuristic,
    elevator
):
    """
    Verify that waiting time takes priority over distance.

    Elevator at floor 5:

      P1: Floor 15, request time 0, distance 10.
      P2: Floor 4, request time 20, distance 1.

    The heuristic should select UP toward P1,
    even though P2 is much closer.
    """

    add_waiting(elevator, "P1", 15, 18, 0)
    add_waiting(elevator, "P2", 4, 2, 20)

    assert heuristic.compute_direction() == elevator.UP


def test_oldest_passenger_below_over_nearest_above(
    heuristic,
    elevator
):
    """
    Verify that an older request below takes precedence
    over a closer, newer request above.

    Elevator at floor 5:

      P1: Floor 0, request time 0.
      P2: Floor 6, request time 20.

    The heuristic should select DOWN.
    """

    add_waiting(elevator, "P1", 0, 3, 0)
    add_waiting(elevator, "P2", 6, 10, 20)

    assert heuristic.compute_direction() == elevator.DOWN


def test_oldest_across_waiting_collections(
    heuristic,
    elevator
):
    """
    Verify that the heuristic compares request times
    across both waiting_up and waiting_down collections.

    An older passenger in waiting_down must be selected
    over a newer passenger in waiting_up.
    """

    add_waiting(elevator, "P1", 10, 15, 20)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.DOWN


def test_oldest_in_up_collection(
    heuristic,
    elevator
):
    """
    Verify that an older passenger in waiting_up
    is selected over a newer passenger in waiting_down.
    """

    add_waiting(elevator, "P1", 10, 15, 0)
    add_waiting(elevator, "P2", 2, 0, 20)

    assert heuristic.compute_direction() == elevator.UP


def test_multiple_passengers_same_floor(
    heuristic,
    elevator
):
    """
    Verify that the heuristic examines every passenger
    in a floor's waiting queue.

    A passenger with an earlier request time may appear
    later in the queue.

    The heuristic must select the earliest request_time,
    not simply the first passenger in FIFO order.
    """

    # Newer passenger at floor 10.
    add_waiting(elevator, "P1", 10, 15, 20)

    # Older passenger added later to the same queue.
    add_waiting(elevator, "P2", 10, 18, 0)

    # Competing passenger below.
    add_waiting(elevator, "P3", 2, 0, 10)

    assert heuristic.compute_direction() == elevator.UP


def test_multiple_passengers_different_floors(
    heuristic,
    elevator
):
    """
    Verify that the heuristic examines all occupied
    pickup floors rather than only the first floor.

    The oldest passenger is at floor 15.
    """

    add_waiting(elevator, "P1", 10, 18, 20)
    add_waiting(elevator, "P2", 15, 18, 0)
    add_waiting(elevator, "P3", 2, 0, 10)

    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Direction reversal
# --------------------------------------------------------

def test_reverse_from_up_to_down(heuristic, elevator):
    """
    Verify that an elevator travelling UP reverses
    when no waiting requests remain above it.

    All waiting passengers are below the elevator.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 2, 0, 0)
    add_waiting(elevator, "P2", 3, 0, 10)

    assert heuristic.compute_direction() == elevator.DOWN


def test_reverse_from_down_to_up(heuristic, elevator):
    """
    Verify that an elevator travelling DOWN reverses
    when no waiting requests remain below it.

    All waiting passengers are above the elevator.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 10, 15, 0)
    add_waiting(elevator, "P2", 12, 18, 10)

    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Tie-breaking behavior
# --------------------------------------------------------

def test_equal_request_times_same_collection(
    heuristic,
    elevator
):
    """
    Verify tie-breaking when passengers have identical
    request times within the same waiting collection.

    The implementation uses a strict less-than comparison:

        passenger.request_time < oldest_passenger.request_time

    Therefore, the first encountered passenger wins.

    waiting_up.floors() returns floors in ascending order.
    """

    add_waiting(elevator, "P1", 2, 10, 0)
    add_waiting(elevator, "P2", 10, 15, 0)

    # Floor 2 is encountered first.
    assert heuristic.compute_direction() == elevator.DOWN


def test_equal_request_times_across_collections(
    heuristic,
    elevator
):
    """
    Verify tie-breaking across waiting collections.

    The heuristic examines waiting_up before waiting_down.

    When request times are equal, the first encountered
    passenger remains the selected passenger.
    """

    # UP passenger at floor 10.
    add_waiting(elevator, "P1", 10, 15, 0)

    # DOWN passenger at floor 2.
    add_waiting(elevator, "P2", 2, 0, 0)

    # waiting_up is examined first.
    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Elevator boundary conditions
# --------------------------------------------------------

def test_lowest_floor(heuristic, elevator):
    """
    Verify that an elevator at floor zero moves UP
    toward a waiting passenger above.
    """

    elevator.current_floor = 0

    add_waiting(elevator, "P1", 10, 15, 0)

    assert heuristic.compute_direction() == elevator.UP


def test_highest_floor(heuristic, elevator):
    """
    Verify that an elevator at the highest floor
    moves DOWN toward a waiting passenger below.
    """

    elevator.current_floor = 19

    add_waiting(elevator, "P1", 10, 2, 0)

    assert heuristic.compute_direction() == elevator.DOWN


# --------------------------------------------------------
# State preservation
# --------------------------------------------------------

def test_compute_direction_does_not_change_floor(
    heuristic,
    elevator
):
    """
    Verify that computing direction does not move
    the elevator.

    The heuristic should only return a direction.
    """

    add_waiting(elevator, "P1", 10, 15, 0)

    original_floor = elevator.current_floor

    heuristic.compute_direction()

    assert elevator.current_floor == original_floor

    elevator.move_one_floor.assert_not_called()


def test_compute_direction_does_not_change_direction(
    heuristic,
    elevator
):
    """
    Verify that computing direction does not directly
    modify the elevator's direction.

    Elevator.set_direction() is responsible for applying
    the selected direction.
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, "P1", 10, 15, 0)

    result = heuristic.compute_direction()

    assert result == elevator.UP
    assert elevator.direction == elevator.IDLE

    elevator.set_direction.assert_not_called()


def test_compute_direction_does_not_modify_queues(
    heuristic,
    elevator
):
    """
    Verify that computing direction does not remove
    or reorder waiting passengers.

    The heuristic should inspect the collections
    without modifying their contents.
    """

    p1 = add_waiting(elevator, "P1", 2, 10, 10)
    p2 = add_waiting(elevator, "P2", 10, 2, 0)

    original_up = list(elevator.waiting_up.get(2))
    original_down = list(elevator.waiting_down.get(10))

    heuristic.compute_direction()

    assert list(elevator.waiting_up.get(2)) == original_up
    assert list(elevator.waiting_down.get(10)) == original_down

    assert p1.is_waiting
    assert p2.is_waiting


# --------------------------------------------------------
# Deterministic behavior
# --------------------------------------------------------

def test_repeated_direction_computation(
    heuristic,
    elevator
):
    """
    Verify that repeated calls with unchanged elevator
    state return the same direction.

    The heuristic should be deterministic.
    """

    add_waiting(elevator, "P1", 10, 15, 0)
    add_waiting(elevator, "P2", 2, 0, 20)

    first = heuristic.compute_direction()
    second = heuristic.compute_direction()
    third = heuristic.compute_direction()

    assert first == second == third == elevator.UP


# --------------------------------------------------------
# Priority rule interactions
# --------------------------------------------------------

def test_current_floor_over_directional_persistence(
    heuristic,
    elevator
):
    """
    Verify that current-floor requests take precedence
    over directional persistence.

    Elevator at floor 5, travelling DOWN:
      - UP request at floor 5.
      - DOWN request at floor 2.

    The current-floor UP request must win.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 5, 10, 20)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.UP


def test_directional_persistence_over_oldest_request(
    heuristic,
    elevator
):
    """
    Verify that Rule 3 takes precedence over Rule 4.

    Elevator at floor 5, travelling UP:
      - Newer request at floor 10.
      - Older request at floor 2.

    The elevator must continue UP.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 10, 15, 20)
    add_waiting(elevator, "P2", 2, 0, 0)

    assert heuristic.compute_direction() == elevator.UP


def test_oldest_request_when_idle(
    heuristic,
    elevator
):
    """
    Verify that Rule 4 is applied when:
      - The elevator is IDLE.
      - No passengers are waiting at the current floor.

    The oldest passenger should determine the direction.
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, "P1", 10, 15, 0)
    add_waiting(elevator, "P2", 2, 0, 20)

    assert heuristic.compute_direction() == elevator.UP
