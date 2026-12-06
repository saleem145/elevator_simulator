from unittest.mock import Mock

import pytest

from src.passenger import Passenger
from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with real passenger
    collections.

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
def mock_system(elevators):
    """
    Create a mocked System containing the elevators.

    By default, all elevators are eligible to serve
    any passenger request.

    Tests can override eligible_elevators.return_value
    to simulate zoning and express elevator restrictions.
    """

    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh EstimatedWaitTimeScheduler.

    The scheduler is constructed without System.

    System is attached separately using set_system().

    Each test receives an independent scheduler instance.
    """

    scheduler = EstimatedWaitTimeScheduler()

    scheduler.set_system(mock_system)

    return scheduler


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


# ========================================================
# Helper functions
# ========================================================

def add_waiting(
    elevator,
    passenger_id,
    source,
    destination,
    request_time=0
):
    """
    Add a real Passenger to a mocked elevator's
    appropriate waiting collection.

    Waiting passengers are indexed by pickup floor
    and requested direction.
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
    without executing Elevator boarding logic.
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


# ========================================================
# Scheduler initialization
# ========================================================

def test_initialization(scheduler, mock_system, elevators):
    """
    Verify that the scheduler:
      - Inherits from BaseScheduler.
      - Inherits from CostBasedScheduler.
      - Retains the original System reference.
      - Can access the elevators through System.
    """

    assert isinstance(
        scheduler,
        EstimatedWaitTimeScheduler
    )

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system
    assert scheduler.system.elevators is elevators
    assert len(scheduler.system.elevators) == 3


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that select_elevator() is inherited
    from CostBasedScheduler.

    The concrete scheduler only needs to implement
    the cost function.
    """

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_cost(scheduler):
    """
    Verify that cost() is implemented directly
    by EstimatedWaitTimeScheduler.
    """

    assert (
        scheduler.cost.__func__
        is EstimatedWaitTimeScheduler.cost
    )


def test_empty_elevator_collection():
    """
    Verify that the scheduler can be attached to
    a mocked System containing no elevators.

    The real System constructor rejects empty elevator
    collections, but BaseScheduler does not validate them.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedWaitTimeScheduler()
    scheduler.set_system(system)

    assert scheduler.system is system
    assert scheduler.system.elevators == []


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_without_system():
    """
    Verify that the scheduler can be constructed
    independently of System.
    """

    scheduler = EstimatedWaitTimeScheduler()

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system):
    """
    Verify that set_system() stores the original
    System reference.
    """

    scheduler = EstimatedWaitTimeScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    Verify that None cannot be attached as System.
    """

    scheduler = EstimatedWaitTimeScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    Verify that a scheduler already attached to one
    System cannot be attached to another.
    """

    scheduler = EstimatedWaitTimeScheduler()
    scheduler.set_system(mock_system)

    other_system = Mock()

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(other_system)

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system):
    """
    Verify that attaching the same System repeatedly
    does not modify scheduler state.
    """

    scheduler = EstimatedWaitTimeScheduler()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state
    assert scheduler.system is mock_system


def test_selection_after_deferred_attachment(
    mock_system,
    elevators
):
    """
    Verify that the scheduler can select elevators
    after System has been attached.

    Elevator positions:
        E0 = 0
        E1 = 10
        E2 = 20

    Passenger pickup floor = 12.

    Expected: Elevator 1.
    """

    scheduler = EstimatedWaitTimeScheduler()

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


# ========================================================
# Sweep endpoint: IDLE elevator
# ========================================================

def test_sweep_endpoint_idle(scheduler, elevators):
    """
    Verify that an IDLE elevator has no active sweep.

    Its sweep endpoint should be its current floor.
    """

    elevator = elevators[1]

    assert scheduler.get_sweep_endpoint(elevator) == 10


# ========================================================
# Sweep endpoint: UP direction
# ========================================================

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
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    add_waiting(elevator, "P1", 15, 20)
    add_waiting(elevator, "P2", 30, 5)

    assert scheduler.get_sweep_endpoint(elevator) == 30


# ========================================================
# Sweep endpoint: DOWN direction
# ========================================================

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


# ========================================================
# Estimated waiting time: IDLE elevator
# ========================================================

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


# ========================================================
# Estimated waiting time: UP direction
# ========================================================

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

    Estimated path:
        10 -> 20 -> 15

    Expected estimate: 15.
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

    Estimated path:
        10 -> 20 -> 5

    Expected estimate: 25.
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
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    passenger = Passenger("P1", 5, 0, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


# ========================================================
# Estimated waiting time: DOWN direction
# ========================================================

def test_estimate_down_same_direction(
    scheduler,
    elevators
):
    """
    Verify that a DOWN elevator above a downward
    passenger estimates direct travel time.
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

    Estimated path:
        10 -> 2 -> 5

    Expected estimate: 11.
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

    Estimated path:
        10 -> 2 -> 15

    Expected estimate: 21.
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
    """

    elevator = elevators[1]
    elevator.direction = elevator.DOWN

    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.estimate_wait_time(
        elevator,
        passenger
    ) == 5


# ========================================================
# Estimated waiting time: Invalid direction
# ========================================================

def test_estimate_invalid_direction(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that unsupported elevator direction values
    are rejected.

    This covers the defensive validation branch.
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


# ========================================================
# Cost function
# ========================================================

def test_cost_equals_estimated_wait_time(
    scheduler,
    elevators
):
    """
    Verify that cost() delegates to estimate_wait_time().

    The cost is the estimated number of simulation
    steps until the passenger is picked up.
    """

    elevator = elevators[1]
    passenger = Passenger("P1", 15, 20, 0)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 5


def test_cost_delegates_to_estimate_wait_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() calls estimate_wait_time()
    with the supplied elevator and passenger.

    This isolates the cost interface from the
    estimation implementation.
    """

    calls = []

    def mock_estimate(elevator, request):
        calls.append((elevator, request))
        return 17

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        mock_estimate
    )

    result = scheduler.cost(
        elevators[0],
        passenger
    )

    assert result == 17
    assert calls == [(elevators[0], passenger)]


# ========================================================
# Elevator selection
# ========================================================

def test_select_nearest_idle_elevator(
    scheduler,
    elevators,
    mock_system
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

    Expected: Elevator 1.
    """

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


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

    E1 and E2 both estimate 5 steps.
    E1 wins because it appears first.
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
    Verify that an IDLE elevator is preferred over
    an elevator moving away from the passenger.

    E1 must finish its upward sweep before reversing.
    E2 is idle and closer to the pickup floor.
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

    Estimates:
        E0 = 12
        E1 = 22
        E2 = 8

    Expected: Elevator 2.
    """

    elevators[1].direction = elevators[1].DOWN

    add_onboard(elevators[1], "P0", 15, 0)

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


# ========================================================
# Eligibility-aware scheduling
# ========================================================

def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that the scheduler selects the only eligible
    elevator, even if another elevator is closer.

    This simulates a zoned elevator configuration.
    """

    passenger = Passenger("P1", 12, 18, 0)

    mock_system.eligible_elevators.return_value = [
        elevators[0]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_select_fastest_among_eligible_elevators(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that the scheduler minimizes estimated
    waiting time only among eligible elevators.

    E1 is physically closest but is not eligible.

    Eligible elevators:
        E0 at floor 0, estimate 12
        E2 at floor 20, estimate 8

    Expected: Elevator 2.
    """

    passenger = Passenger("P1", 12, 18, 0)

    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_ineligible_elevator_is_not_evaluated(
    scheduler,
    mock_system,
    elevators,
    monkeypatch
):
    """
    Verify that the scheduler does not calculate waiting
    times for ineligible elevators.

    Eligibility filtering must occur before optimization.
    """

    passenger = Passenger("P1", 12, 18, 0)

    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    evaluated = []

    original = scheduler.estimate_wait_time

    def track_estimate(elevator, request):
        evaluated.append(elevator)
        return original(elevator, request)

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        track_estimate
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]
    assert evaluated == [elevators[2]]


def test_eligibility_changes_between_requests(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligible elevators are retrieved
    for every new passenger request.

    Different journeys may have different eligible sets.
    """

    first_passenger = Passenger("P1", 5, 10, 0)
    second_passenger = Passenger("P2", 15, 25, 1)

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]]
    ]

    first = scheduler.select_elevator(first_passenger)
    second = scheduler.select_elevator(second_passenger)

    assert first is elevators[0]
    assert second is elevators[2]

    assert mock_system.eligible_elevators.call_count == 2


# ========================================================
# Tie-breaking
# ========================================================

def test_select_elevator_tie(
    scheduler,
    elevators
):
    """
    Verify that equal estimates are resolved in favor
    of the first eligible elevator.

    E1 and E2 are equally distant from floor 15.
    """

    passenger = Passenger("P1", 15, 25, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_elevator_all_equal():
    """
    Verify that the first eligible elevator is selected
    when all elevators have identical estimates.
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

    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    scheduler = EstimatedWaitTimeScheduler()
    scheduler.set_system(system)

    passenger = Passenger("P1", 15, 20, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_tie_uses_eligible_list_order(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that tie-breaking follows the order returned
    by System.eligible_elevators().

    E1 and E2 both estimate five steps.
    Their order is reversed in the eligible list.
    """

    passenger = Passenger("P1", 15, 25, 0)

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


# ========================================================
# Empty eligible elevator collection
# ========================================================

def test_select_no_elevators():
    """
    Verify that an empty System produces ValueError
    when no eligible elevators are available.

    The real System constructor rejects empty elevator
    collections, but the mock permits testing this case.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedWaitTimeScheduler()
    scheduler.set_system(system)

    passenger = Passenger("P1", 5, 10, 0)

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_select_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that a System containing elevators still
    raises ValueError if none can serve the passenger.

    This represents a journey requiring a transfer
    or a journey outside all elevator service areas.
    """

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


# ========================================================
# Scheduler responsibility
# ========================================================

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler only selects an elevator.

    Passenger registration remains the responsibility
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
    Verify that selecting an elevator does not modify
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


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that repeated selections with unchanged
    elevator state produce the same result.

    Unlike round robin or least-recently-assigned
    scheduling, this scheduler maintains no assignment
    rotation or history.
    """

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third


# ========================================================
# Capacity behavior
# ========================================================

def test_full_elevator_not_penalized(
    scheduler,
    elevators
):
    """
    Document the current behavior for full elevators.

    The estimator does not currently consider capacity.

    Therefore, a full elevator may still be selected
    if its estimated pickup time is shortest.
    """

    elevator = elevators[1]
    elevator.direction = elevator.UP

    elevator.available_capacity.return_value = 0

    passenger = Passenger("P1", 12, 18, 0)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevator

    elevator.available_capacity.assert_not_called()


# ========================================================
# Reset behavior
# ========================================================

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    Verify that the stateless scheduler inherits
    BaseScheduler.reset().
    """

    assert (
        scheduler.reset.__func__
        is BaseScheduler.reset
    )


def test_reset_preserves_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that reset() preserves the original
    System reference.
    """

    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Verify that repeated resets do not modify
    scheduler state.
    """

    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


# ========================================================
# Scheduler reference semantics
# ========================================================

def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler stores the original
    System reference rather than copying it.

    This behavior is inherited from BaseScheduler.
    """

    assert scheduler.system is mock_system
