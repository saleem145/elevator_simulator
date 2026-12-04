from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.direction_heuristics.nearest_request_heuristic import (
    NearestRequestHeuristic
)


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevator():
    """
    Create a mocked elevator with real passenger collections.

    Mocking the elevator isolates the direction heuristic
    from movement, boarding, and dropoff behavior.

    Real PassengerCollection objects are used because
    the heuristic relies on their floor-query methods.

    The elevator starts:
      - At floor 5.
      - In the IDLE state.
      - With no waiting passengers.
    """

    elevator = Mock()

    # Direction constants match those defined in Elevator.
    elevator.IDLE = 0
    elevator.UP = 1
    elevator.DOWN = -1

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
    Create a fresh NearestRequestHeuristic associated
    with the mocked elevator.
    """

    return NearestRequestHeuristic(elevator)


# --------------------------------------------------------
# Helper functions
# --------------------------------------------------------

def add_waiting(elevator, floor, direction):
    """
    Add a placeholder passenger to the appropriate
    waiting collection.

    The heuristic only examines occupied floors and
    passenger counts, so actual Passenger objects
    are unnecessary for these tests.
    """

    passenger = object()

    if direction == elevator.UP:
        elevator.waiting_up.add(floor, passenger)

    elif direction == elevator.DOWN:
        elevator.waiting_down.add(floor, passenger)

    else:
        raise ValueError("Invalid passenger direction")

    return passenger


# --------------------------------------------------------
# Initialization
# --------------------------------------------------------

def test_initialization(heuristic, elevator):
    """
    Verify that the heuristic stores a reference
    to the associated elevator.
    """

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
    """

    add_waiting(elevator, 5, elevator.UP)
    add_waiting(elevator, 2, elevator.DOWN)
    add_waiting(elevator, 10, elevator.UP)

    assert heuristic.compute_direction() == elevator.UP


def test_current_floor_down_request(heuristic, elevator):
    """
    Verify that a DOWN request at the current floor
    is selected when no UP request exists there.
    """

    add_waiting(elevator, 5, elevator.DOWN)
    add_waiting(elevator, 10, elevator.UP)

    assert heuristic.compute_direction() == elevator.DOWN


def test_current_floor_up_priority(heuristic, elevator):
    """
    Verify that UP requests take precedence when
    passengers are waiting in both directions
    at the current floor.
    """

    add_waiting(elevator, 5, elevator.UP)
    add_waiting(elevator, 5, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


def test_current_floor_request_overrides_direction(
    heuristic,
    elevator
):
    """
    Verify that a request at the current floor can
    override the elevator's existing direction.

    An elevator previously travelling UP will select
    DOWN if only downward passengers are waiting
    at its current floor.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, 5, elevator.DOWN)
    add_waiting(elevator, 10, elevator.UP)

    assert heuristic.compute_direction() == elevator.DOWN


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

    add_waiting(elevator, 10, elevator.UP)

    assert heuristic.compute_direction() == elevator.UP


def test_continue_up_with_down_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling UP continues
    upward even when the request ahead is for
    downward travel.

    The elevator must first reach the pickup floor.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, 10, elevator.DOWN)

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

    add_waiting(elevator, 2, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.DOWN


def test_continue_down_with_up_request_ahead(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling DOWN continues
    downward even when a lower-floor passenger
    wants to travel upward.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, 2, elevator.UP)

    assert heuristic.compute_direction() == elevator.DOWN


def test_up_persistence_over_nearer_request_behind(
    heuristic,
    elevator
):
    """
    Verify that directional persistence takes priority
    over nearest-request selection.

    Elevator at floor 5, travelling UP:
      - Request at floor 10 (ahead).
      - Request at floor 4 (behind, but closer).

    The heuristic should continue UP.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, 10, elevator.UP)
    add_waiting(elevator, 4, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


def test_down_persistence_over_nearer_request_behind(
    heuristic,
    elevator
):
    """
    Verify that an elevator travelling DOWN continues
    downward even when a closer request exists above.

    Elevator at floor 5, travelling DOWN:
      - Request at floor 1 (ahead).
      - Request at floor 6 (behind, but closer).

    The heuristic should continue DOWN.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, 1, elevator.UP)
    add_waiting(elevator, 6, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.DOWN


# --------------------------------------------------------
# Rule 4: Nearest-request selection
# --------------------------------------------------------

def test_idle_selects_nearest_above(heuristic, elevator):
    """
    Verify that an IDLE elevator moves toward
    the nearest waiting floor when it is above.
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, 8, elevator.UP)
    add_waiting(elevator, 15, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


def test_idle_selects_nearest_below(heuristic, elevator):
    """
    Verify that an IDLE elevator moves toward
    the nearest waiting floor when it is below.
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, 2, elevator.UP)
    add_waiting(elevator, 15, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.DOWN


def test_idle_selects_closest_request(
    heuristic,
    elevator
):
    """
    Verify that an IDLE elevator compares distances
    to waiting floors on both sides.

    Elevator at floor 5:
      - Floor 3 is two floors away.
      - Floor 10 is five floors away.

    The heuristic should select DOWN.
    """

    add_waiting(elevator, 3, elevator.UP)
    add_waiting(elevator, 10, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.DOWN


def test_reverse_from_up_to_down(heuristic, elevator):
    """
    Verify that an elevator travelling UP reverses
    when no waiting requests remain above it.

    All remaining requests are below.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, 2, elevator.DOWN)
    add_waiting(elevator, 3, elevator.UP)

    assert heuristic.compute_direction() == elevator.DOWN


def test_reverse_from_down_to_up(heuristic, elevator):
    """
    Verify that an elevator travelling DOWN reverses
    when no waiting requests remain below it.

    All remaining requests are above.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, 8, elevator.UP)
    add_waiting(elevator, 12, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Nearest-request tie-breaking
# --------------------------------------------------------

def test_nearest_request_tie_same_collection(
    heuristic,
    elevator
):
    """
    Verify tie-breaking when equally distant requests
    exist in the same waiting collection.

    Elevator at floor 5:
      - Request at floor 3.
      - Request at floor 7.

    Both are two floors away.

    Since floors() returns a sorted list, floor 3
    appears first and is selected.
    """

    add_waiting(elevator, 3, elevator.UP)
    add_waiting(elevator, 7, elevator.UP)

    assert heuristic.compute_direction() == elevator.DOWN


def test_nearest_request_tie_across_collections(
    heuristic,
    elevator
):
    """
    Document tie-breaking across waiting collections.

    The implementation concatenates:

        waiting_up.floors() + waiting_down.floors()

    Therefore, when two floors are equally distant,
    a floor from waiting_up is considered first,
    even if it is numerically higher.
    """

    # Floor 7 appears in waiting_up.
    add_waiting(elevator, 7, elevator.UP)

    # Floor 3 appears in waiting_down.
    add_waiting(elevator, 3, elevator.DOWN)

    # Both are two floors from floor 5.
    # Floor 7 appears first in the concatenated list.
    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Passenger count independence
# --------------------------------------------------------

def test_direction_independent_of_passenger_count(
    heuristic,
    elevator
):
    """
    Verify that the heuristic considers occupied
    pickup floors rather than the number of passengers.

    A nearby floor with one passenger should take
    precedence over a distant floor with many passengers
    when the elevator is IDLE.
    """

    add_waiting(elevator, 6, elevator.UP)

    for _ in range(10):
        add_waiting(elevator, 15, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


# --------------------------------------------------------
# Elevator boundary conditions
# --------------------------------------------------------

def test_lowest_floor(heuristic, elevator):
    """
    Verify that an elevator at floor zero selects UP
    when waiting passengers are at higher floors.
    """

    elevator.current_floor = 0

    add_waiting(elevator, 5, elevator.UP)

    assert heuristic.compute_direction() == elevator.UP


def test_highest_floor(heuristic, elevator):
    """
    Verify that an elevator at the highest floor
    selects DOWN when waiting passengers are below.
    """

    elevator.current_floor = 19

    add_waiting(elevator, 10, elevator.DOWN)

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

    add_waiting(elevator, 10, elevator.UP)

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

    Applying the selected direction is the responsibility
    of Elevator.set_direction().
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, 10, elevator.UP)

    result = heuristic.compute_direction()

    assert result == elevator.UP
    assert elevator.direction == elevator.IDLE

    elevator.set_direction.assert_not_called()


def test_compute_direction_does_not_modify_queues(
    heuristic,
    elevator
):
    """
    Verify that the heuristic does not remove passengers
    from waiting collections.

    Direction computation should be read-only.
    """

    add_waiting(elevator, 2, elevator.UP)
    add_waiting(elevator, 10, elevator.DOWN)

    original_up = elevator.waiting_up.count()
    original_down = elevator.waiting_down.count()

    heuristic.compute_direction()

    assert elevator.waiting_up.count() == original_up
    assert elevator.waiting_down.count() == original_down


# --------------------------------------------------------
# Deterministic behavior
# --------------------------------------------------------

def test_repeated_direction_computation(
    heuristic,
    elevator
):
    """
    Verify that repeated computations with unchanged
    elevator state return the same direction.

    The heuristic should be deterministic.
    """

    add_waiting(elevator, 10, elevator.UP)

    first = heuristic.compute_direction()
    second = heuristic.compute_direction()
    third = heuristic.compute_direction()

    assert first == second == third == elevator.UP


# --------------------------------------------------------
# Combined priority rules
# --------------------------------------------------------

def test_priority_order_current_floor_over_persistence(
    heuristic,
    elevator
):
    """
    Verify that current-floor requests take precedence
    over directional persistence.

    Elevator at floor 5, travelling DOWN:
      - UP request at floor 5.
      - DOWN request at floor 2.

    Although a request exists ahead in the current
    direction, the current-floor UP request wins.
    """

    elevator.direction = elevator.DOWN

    add_waiting(elevator, 5, elevator.UP)
    add_waiting(elevator, 2, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP


def test_priority_order_persistence_over_nearest(
    heuristic,
    elevator
):
    """
    Verify that directional persistence takes precedence
    over nearest-request selection.

    Elevator at floor 5, travelling UP:
      - Waiting passenger at floor 4.
      - Waiting passenger at floor 12.

    Even though floor 4 is closer, the elevator
    should continue UP.
    """

    elevator.direction = elevator.UP

    add_waiting(elevator, 4, elevator.DOWN)
    add_waiting(elevator, 12, elevator.UP)

    assert heuristic.compute_direction() == elevator.UP


def test_priority_order_nearest_when_idle(
    heuristic,
    elevator
):
    """
    Verify that nearest-request selection applies
    when the elevator is IDLE and no passengers
    are waiting at the current floor.

    Elevator at floor 5:
      - Request at floor 2 (distance 3).
      - Request at floor 6 (distance 1).

    The heuristic should select UP.
    """

    elevator.direction = elevator.IDLE

    add_waiting(elevator, 2, elevator.UP)
    add_waiting(elevator, 6, elevator.DOWN)

    assert heuristic.compute_direction() == elevator.UP
