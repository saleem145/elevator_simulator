from unittest.mock import Mock

import pytest

from src.passenger import Passenger
from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with real passenger collections.

    Initial positions:
      - Elevator 0: Floor 0
      - Elevator 1: Floor 10
      - Elevator 2: Floor 20

    All elevators initially:
      - Are IDLE.
      - Have no waiting passengers.
      - Have no onboard passengers.

    Real PassengerCollection objects allow the scheduler
    to inspect actual pickup and destination floors.

    Mocking Elevator avoids involving movement, boarding,
    and direction-selection heuristics.
    """

    result = []

    for i, floor in enumerate([0, 10, 20]):

        elevator = Mock()

        elevator.id = i

        # Direction constants matching Elevator.
        elevator.IDLE = 0
        elevator.UP = 1
        elevator.DOWN = -1

        elevator.current_floor = floor
        elevator.direction = elevator.IDLE

        # Waiting passengers indexed by pickup floor.
        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()

        # Onboard passengers indexed by destination floor.
        elevator.travelling_up = PassengerCollection()
        elevator.travelling_down = PassengerCollection()

        result.append(elevator)

    return result


@pytest.fixture
def scheduler(elevators):
    """
    Create a fresh scheduler for each test.

    The scheduler retains references to the three
    mocked elevators.
    """

    return EstimatedWaitTimeScheduler(elevators)


@pytest.fixture
def passenger():
    """
    Create a passenger requesting upward travel.

    Source: Floor 15
    Destination: Floor 25
    Request time: 0
    """

    return Passenger(
        passenger_id="P1",
        source=15,
        destination=25,
        request_time=0
    )


# --------------------------------------------------------
# Helper functions
# --------------------------------------------------------

def add_waiting(
    elevator,
    passenger_id,
    source,
    destination,
    request_time=0
):
    """
    Add a real Passenger object to the appropriate
    waiting collection of a mocked elevator.

    Waiting passengers are indexed by pickup floor
    and desired direction of travel.
    """

    passenger = Passenger(
        passenger_id=passenger_id,
        source=source,
        destination=destination,
        request_time=request_time
    )

    if passenger.direction == elevator.UP:
        elevator.waiting_up.add(source, passenger)
    else:
        elevator.waiting_down.add(source, passenger)

    return passenger


def add_onboard(
    elevator,
    passenger_id,
    source,
    destination
):
    """
    Add a passenger to an onboard collection.

    The passenger is marked as boarded and indexed
    by destination floor.

    This simulates an existing elevator commitment
    without executing the Elevator boarding logic.
    """

    passenger = Passenger(
        passenger_id=passenger_id,
        source=source,
        destination=destination,
        request_time=0
    )

    passenger.board(0)

    if passenger.direction == elevator.UP:
        elevator.travelling_up.add(destination, passenger)
    else:
        elevator.travelling_down.add(destination, passenger)

    return passenger


# --------------------------------------------------------
# Scheduler initialization
# --------------------------------------------------------

def test_initialization(scheduler, elevators):
    """
    Verify that the scheduler:
      - Inherits from BaseScheduler.
      - Retains the original elevator collection.
    """

    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.elevators is elevators

    assert len(scheduler.elevators) == 3


def test_empty_elevator_collection():
    """
    Verify that the scheduler constructor accepts
    an empty elevator collection.

    Elevator selection should reject this condition.
    """

    scheduler = EstimatedWaitTimeScheduler([])

    assert scheduler.elevators == []


# --------------------------------------------------------
# Sweep endpoint: IDLE elevator
# --------------------------------------------------------

def test_sweep_endpoint_idle(scheduler, elevators):
    """
    Verify that an IDLE elevator has no active sweep.

    Its sweep endpoint should be its current floor.
    """

    elevator = elevators[1]

    assert scheduler.get_sweep_endpoint(elevator) == 10


# --------------------------------------------------------
# Sweep endpoint: UP direction
# --------------------------------------------------------

def test_sweep_endpoint_up_no_requests(scheduler, elevators):
    """
    Verify that an UP elevator without pending requests
    has its current floor as the sweep endpoint.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    assert scheduler.get_sweep_endpoint(elevator) == 10


def test_sweep_endpoint_up_waiting_requests(
    scheduler,
    elevators
):
    """
    Verify that the upward sweep endpoint is the
    highest waiting pickup floor above the elevator.

    Requests below the current floor are ignored.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 15, 20)
    add_waiting(elevator, "P2", 18, 25)
    add_waiting(elevator, "P3", 5, 8)

    assert scheduler.get_sweep_endpoint(elevator) == 18


def test_sweep_endpoint_up_onboard_destinations(
    scheduler,
    elevators
):
    """
    Verify that onboard destinations are included
    when calculating the upward sweep endpoint.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_onboard(elevator, "P1", 5, 25)
    add_waiting(elevator, "P2", 18, 20)

    assert scheduler.get_sweep_endpoint(elevator) == 25


def test_sweep_endpoint_up_both_directions(
    scheduler,
    elevators
):
    """
    Verify that both UP and DOWN waiting collections
    contribute pickup floors to the sweep endpoint.

    The scheduler considers all assigned pickup floors,
    regardless of passenger direction.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 15, 20)
    add_waiting(elevator, "P2", 30, 5)

    assert scheduler.get_sweep_endpoint(elevator) == 30


# --------------------------------------------------------
# Sweep endpoint: DOWN direction
# --------------------------------------------------------

def test_sweep_endpoint_down_no_requests(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator without pending
    requests has its current floor as the endpoint.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    assert scheduler.get_sweep_endpoint(elevator) == 10


def test_sweep_endpoint_down_waiting_requests(
    scheduler,
    elevators
):
    """
    Verify that the downward sweep endpoint is the
    lowest waiting pickup floor below the elevator.

    Requests above the current floor are ignored.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 5, 0)
    add_waiting(elevator, "P2", 2, 0)
    add_waiting(elevator, "P3", 15, 20)

    assert scheduler.get_sweep_endpoint(elevator) == 2


def test_sweep_endpoint_down_onboard_destinations(
    scheduler,
    elevators
):
    """
    Verify that onboard destinations contribute
    to the downward sweep endpoint.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    add_onboard(elevator, "P1", 15, 1)
    add_waiting(elevator, "P2", 5, 0)

    assert scheduler.get_sweep_endpoint(elevator) == 1


def test_sweep_endpoint_down_both_directions(
    scheduler,
    elevators
):
    """
    Verify that both waiting collections contribute
    to the downward sweep endpoint.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    add_waiting(elevator, "P1", 5, 0)
    add_waiting(elevator, "P2", 2, 15)

    assert scheduler.get_sweep_endpoint(elevator) == 2


# --------------------------------------------------------
# Estimated waiting time: IDLE elevator
# --------------------------------------------------------

def test_estimate_idle_elevator_above(
    scheduler,
    elevators
):
    """
    Verify that an IDLE elevator estimates pickup time
    using absolute floor distance.

    Elevator at floor 10.
    Passenger waiting at floor 15.

    Expected estimate: 5 simulation steps.
    """

    elevator = elevators[1]

    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


def test_estimate_idle_elevator_below(
    scheduler,
    elevators
):
    """
    Verify that an IDLE elevator can estimate pickup
    time for a passenger below its current floor.
    """

    elevator = elevators[1]

    passenger = Passenger("P1", 5, 0, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


def test_estimate_idle_elevator_same_floor(
    scheduler,
    elevators
):
    """
    Verify that an IDLE elevator already at the
    pickup floor has an estimated waiting time of zero.
    """

    elevator = elevators[1]

    passenger = Passenger("P1", 10, 15, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 0


# --------------------------------------------------------
# Estimated waiting time: UP direction
# --------------------------------------------------------

def test_estimate_up_same_direction(
    scheduler,
    elevators
):
    """
    Verify that an UP elevator below an upward
    passenger estimates direct travel time.

    Elevator at floor 10.
    Passenger at floor 15 travelling UP.

    Expected estimate: 5.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


def test_estimate_up_opposite_direction(
    scheduler,
    elevators
):
    """
    Verify that an UP elevator does not assume it
    can immediately pick up a DOWN passenger.

    Elevator at floor 10.
    Existing upward commitment to floor 20.
    Passenger at floor 15 travelling DOWN.

    Estimated path:
        10 -> 20 -> 15

    Expected estimate: 10 + 5 = 15.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_onboard(elevator, "P0", 5, 20)

    passenger = Passenger("P1", 15, 5, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 15


def test_estimate_up_passenger_behind(
    scheduler,
    elevators
):
    """
    Verify that an UP elevator estimates a reversal
    when the passenger is below its current floor.

    Elevator at floor 10.
    Existing commitment to floor 20.
    Passenger waiting at floor 5.

    Estimated path:
        10 -> 20 -> 5

    Expected estimate: 10 + 15 = 25.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_onboard(elevator, "P0", 5, 20)

    passenger = Passenger("P1", 5, 0, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 25


def test_estimate_up_no_commitments(
    scheduler,
    elevators
):
    """
    Verify that an UP elevator with no pending
    commitments uses its current floor as endpoint.

    Elevator at floor 10.
    Passenger at floor 5 travelling DOWN.

    Expected estimate: 5.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    passenger = Passenger("P1", 5, 0, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


# --------------------------------------------------------
# Estimated waiting time: DOWN direction
# --------------------------------------------------------

def test_estimate_down_same_direction(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator above a downward
    passenger estimates direct travel time.

    Elevator at floor 10.
    Passenger at floor 5 travelling DOWN.

    Expected estimate: 5.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    passenger = Passenger("P1", 5, 0, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


def test_estimate_down_opposite_direction(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator estimates finishing
    its downward sweep before serving an UP passenger.

    Elevator at floor 10.
    Existing commitment to floor 2.
    Passenger at floor 5 travelling UP.

    Estimated path:
        10 -> 2 -> 5

    Expected estimate: 8 + 3 = 11.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    add_onboard(elevator, "P0", 15, 2)

    passenger = Passenger("P1", 5, 15, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 11


def test_estimate_down_passenger_behind(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator estimates a reversal
    when the passenger is above its current floor.

    Elevator at floor 10.
    Existing commitment to floor 2.
    Passenger waiting at floor 15.

    Estimated path:
        10 -> 2 -> 15

    Expected estimate: 8 + 13 = 21.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    add_onboard(elevator, "P0", 15, 2)

    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 21


def test_estimate_down_no_commitments(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator with no pending
    commitments uses its current floor as endpoint.

    Elevator at floor 10.
    Passenger at floor 15 travelling UP.

    Expected estimate: 5.
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


# --------------------------------------------------------
# Estimated waiting time: Invalid direction
# --------------------------------------------------------

def test_estimate_invalid_direction(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that unsupported elevator direction values
    are rejected.

    This tests the defensive validation branch.
    """

    elevator = elevators[1]
    elevator.direction = 99

    with pytest.raises(
        ValueError,
        match="Invalid elevator direction"
    ):
        scheduler.estimate_wait_time(
            elevator,
            passenger
        )


# --------------------------------------------------------
# Elevator selection
# --------------------------------------------------------

def test_select_nearest_idle_elevator(
    scheduler,
    elevators
):
    """
    Verify that the scheduler selects the IDLE elevator
    closest to the passenger's pickup floor.

    Elevator positions:
        E0 = 0
        E1 = 10
        E2 = 20

    Passenger pickup floor = 12.

    Estimated waiting times:
        E0 = 12
        E1 = 2
        E2 = 8

    Elevator 1 should be selected.
    """

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_elevator_moving_toward_passenger(
    scheduler,
    elevators
):
    """
    Verify that an elevator already travelling toward
    the passenger in the correct direction can be selected.

    E0: Floor 0, IDLE.
    E1: Floor 10, moving UP.
    E2: Floor 20, IDLE.

    Passenger at floor 15 travelling UP.

    Estimated waiting times:
        E0 = 15
        E1 = 5
        E2 = 5

    E1 and E2 tie, so E1 is selected because it appears first.
    """

    elevators[1].direction = elevators[1].UP

    passenger = Passenger("P1", 15, 25, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_idle_over_wrong_direction(
    scheduler,
    elevators
):
    """
    Verify that an IDLE elevator can be selected over
    a moving elevator that must reverse direction.

    E0: Floor 0, IDLE.
    E1: Floor 10, moving UP with commitment to floor 20.
    E2: Floor 20, IDLE.

    Passenger at floor 15 travelling DOWN.

    Estimates:
        E0 = 15
        E1 = 15
        E2 = 5

    E2 should be selected.
    """

    elevators[1].direction = elevators[1].UP

    add_onboard(elevators[1], "P0", 5, 20)

    passenger = Passenger("P1", 15, 5, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_select_elevator_with_smallest_estimate(
    scheduler,
    elevators
):
    """
    Verify that selection is based on estimated waiting
    time rather than simply physical distance.

    E1 is physically close but travelling away from
    the passenger with an existing commitment.
    """

    elevators[1].direction = elevators[1].DOWN

    add_onboard(elevators[1], "P0", 15, 0)

    passenger = Passenger("P1", 12, 18, 0)

    # Estimates:
    # E0 = 12
    # E1 = 10 + 12 = 22
    # E2 = 8
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


# --------------------------------------------------------
# Tie-breaking
# --------------------------------------------------------

def test_select_elevator_tie(
    scheduler,
    elevators
):
    """
    Verify that ties are resolved in favor of the
    first elevator in the collection.

    E1 at floor 10 and E2 at floor 20 are both
    five floors from pickup floor 15.
    """

    passenger = Passenger("P1", 15, 25, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_elevator_all_equal():
    """
    Verify that the first elevator is selected when
    all elevators have identical estimated waiting times.
    """

    elevators = []

    for i in range(3):

        elevator = Mock()

        elevator.id = i
        elevator.IDLE = 0
        elevator.UP = 1
        elevator.DOWN = -1

        elevator.current_floor = 10
        elevator.direction = elevator.IDLE

        elevators.append(elevator)

    scheduler = EstimatedWaitTimeScheduler(elevators)

    passenger = Passenger("P1", 15, 20, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


# --------------------------------------------------------
# Empty elevator collection
# --------------------------------------------------------

def test_select_no_elevators():
    """
    Verify that attempting to select an elevator from
    an empty collection raises ValueError.
    """

    scheduler = EstimatedWaitTimeScheduler([])

    passenger = Passenger("P1", 5, 10, 0)

    with pytest.raises(
        ValueError,
        match="No elevators available"
    ):
        scheduler.select_elevator(passenger)


# --------------------------------------------------------
# Scheduler responsibility
# --------------------------------------------------------

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler only selects an elevator.

    Passenger registration must remain the responsibility
    of System.assign_elevator().
    """

    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_scheduler_does_not_modify_elevator_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that selecting an elevator does not change
    elevator positions or directions.
    """

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    scheduler.select_elevator(passenger)

    new_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    assert new_states == original_states


# --------------------------------------------------------
# Deterministic behavior
# --------------------------------------------------------

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that repeated selections with unchanged
    elevator state produce the same result.

    Unlike round-robin scheduling, this scheduler
    does not maintain an assignment index.
    """

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third


# --------------------------------------------------------
# Capacity behavior
# --------------------------------------------------------

def test_full_elevator_not_penalized(
    scheduler,
    elevators
):
    """
    Document the current scheduler behavior for full elevators.

    The initial implementation does not consider capacity
    when estimating pickup time.

    Therefore, a full elevator may still be selected if
    its estimated travel time is shortest.

    This test documents a limitation rather than asserting
    that full elevators should be excluded.
    """

    elevator = elevators[1]

    elevator.direction = elevator.UP

    # The scheduler currently does not inspect capacity.
    elevator.available_capacity.return_value = 0

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevator

    elevator.available_capacity.assert_not_called()


# --------------------------------------------------------
# Scheduler reference semantics
# --------------------------------------------------------

def test_scheduler_retains_elevator_list_reference(elevators):
    """
    Verify that the scheduler stores the original elevator
    collection rather than copying it.

    This behavior is inherited from BaseScheduler.
    """

    scheduler = EstimatedWaitTimeScheduler(elevators)

    assert scheduler.elevators is elevators
