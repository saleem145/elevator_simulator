from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_total_wait_time_scheduler import (
    EstimatedTotalWaitTimeScheduler,
)


# ========================================================
# Helpers
# ========================================================

def make_passenger(request_time):
    """
    Create a passenger with the supplied request timestamp.

    Only request_time is needed for calculating elapsed
    waiting time.
    """
    passenger = Mock()
    passenger.request_time = request_time
    return passenger


def add_waiting_passenger(
    elevator,
    floor,
    request_time,
    direction
):
    """
    Add a passenger to the appropriate waiting queue.

    Passengers are indexed by pickup floor and direction.
    """
    passenger = make_passenger(request_time)

    if direction == "up":
        elevator.waiting_up.add(floor, passenger)
    elif direction == "down":
        elevator.waiting_down.add(floor, passenger)
    else:
        raise ValueError("Invalid test direction")

    return passenger


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three independent mocked elevators with
    real waiting-passenger collections.
    """
    result = []

    for i in range(3):
        elevator = Mock()
        elevator.id = i
        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()
        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a System mock at simulation time 100.

    All elevators are eligible by default.
    """
    system = Mock()
    system.elevators = elevators
    system.current_time = 100
    system.eligible_elevators.return_value = elevators
    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct a scheduler without System, then attach it
    using the new set_system() interface.
    """
    instance = EstimatedTotalWaitTimeScheduler()
    instance.set_system(mock_system)
    return instance


@pytest.fixture
def passenger():
    """Create a new passenger request."""
    return Mock()


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify inheritance and attachment to the original System.
    """
    assert isinstance(
        scheduler,
        EstimatedTotalWaitTimeScheduler
    )
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that selection is inherited from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_cost_implemented_by_concrete_scheduler(scheduler):
    """
    Verify that the concrete scheduler implements cost().
    """
    assert (
        scheduler.cost.__func__
        is EstimatedTotalWaitTimeScheduler.cost
    )
    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


# ========================================================
# Empty waiting collections
# ========================================================

def test_empty_elevator_returns_zero(scheduler, elevators):
    """
    An elevator with no waiting passengers has zero cost.
    """
    assert scheduler.estimate_total_wait_time(
        elevators[0]
    ) == 0


def test_empty_up_queue(scheduler, elevators):
    """
    Verify that downward passengers are counted even
    when the upward queue is empty.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 70, "down")

    assert elevator.waiting_up.is_empty()
    assert scheduler.estimate_total_wait_time(elevator) == 30


def test_empty_down_queue(scheduler, elevators):
    """
    Verify that upward passengers are counted even
    when the downward queue is empty.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")

    assert elevator.waiting_down.is_empty()
    assert scheduler.estimate_total_wait_time(elevator) == 20


# ========================================================
# Single passenger
# ========================================================

@pytest.mark.parametrize(
    "request_time,expected_wait",
    [
        (100, 0),
        (99, 1),
        (90, 10),
        (75, 25),
        (50, 50),
        (0, 100),
    ]
)
def test_single_waiting_passenger(
    scheduler,
    elevators,
    request_time,
    expected_wait
):
    """
    Verify elapsed waiting time:

        current_time - request_time
    """
    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        5,
        request_time,
        "up"
    )

    assert scheduler.estimate_total_wait_time(
        elevator
    ) == expected_wait


def test_single_downward_passenger(scheduler, elevators):
    """
    Downward passengers contribute to accumulated wait.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 65, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 35


# ========================================================
# Multiple passengers
# ========================================================

def test_multiple_upward_passengers(scheduler, elevators):
    """
    Sum waiting times for upward passengers.

    Waits: 10 + 40 + 20 = 70.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 8, 80, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 70


def test_multiple_downward_passengers(scheduler, elevators):
    """
    Sum waiting times for downward passengers.

    Waits: 5 + 50 + 25 = 80.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 95, "down")
    add_waiting_passenger(elevator, 12, 50, "down")
    add_waiting_passenger(elevator, 10, 75, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 80


def test_passengers_in_both_directions(scheduler, elevators):
    """
    Verify that both waiting queues contribute.

    Waits: 10 + 30 + 60 + 20 = 120.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 70, "up")
    add_waiting_passenger(elevator, 15, 40, "down")
    add_waiting_passenger(elevator, 12, 80, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 120


def test_total_waiting_time_not_maximum(
    scheduler,
    elevators
):
    """
    Verify that waiting times are summed, not maximized.

    Waits: 10, 20, 30.
    Total: 60.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 80, "up")
    add_waiting_passenger(elevator, 15, 70, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 60


# ========================================================
# Multiple passengers at the same floor
# ========================================================

def test_multiple_passengers_same_floor(
    scheduler,
    elevators
):
    """
    Every passenger contributes independently,
    even when sharing a pickup floor.

    Waits: 10 + 60 + 30 = 100.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 90, "up")
    add_waiting_passenger(elevator, 5, 40, "up")
    add_waiting_passenger(elevator, 5, 70, "up")

    assert elevator.waiting_up.count(5) == 3
    assert scheduler.estimate_total_wait_time(elevator) == 100


def test_same_floor_both_directions(scheduler, elevators):
    """
    Passengers waiting in opposite directions at the
    same floor must both contribute.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 10, 80, "up")
    add_waiting_passenger(elevator, 10, 30, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 90


def test_multiple_passengers_identical_request_times(
    scheduler,
    elevators
):
    """
    Three passengers each waiting 30 steps contribute 90.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 70, "up")
    add_waiting_passenger(elevator, 5, 70, "up")
    add_waiting_passenger(elevator, 15, 70, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 90


# ========================================================
# Current simulation time
# ========================================================

def test_uses_system_current_time(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that the estimate reads System.current_time
    on each calculation rather than caching it.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 20, "up")

    mock_system.current_time = 50
    assert scheduler.estimate_total_wait_time(elevator) == 30

    mock_system.current_time = 100
    assert scheduler.estimate_total_wait_time(elevator) == 80


def test_total_wait_increases_by_passenger_count(
    scheduler,
    mock_system,
    elevators
):
    """
    Advancing time by one step increases total waiting
    time by one for every waiting passenger.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 20, "up")
    add_waiting_passenger(elevator, 5, 30, "up")
    add_waiting_passenger(elevator, 15, 40, "down")

    mock_system.current_time = 50
    first = scheduler.estimate_total_wait_time(elevator)

    mock_system.current_time = 51
    second = scheduler.estimate_total_wait_time(elevator)

    assert first == 60
    assert second == 63
    assert second - first == 3


def test_empty_elevator_at_later_time(
    scheduler,
    mock_system,
    elevators
):
    """
    An empty elevator has zero waiting-time cost,
    regardless of simulation time.
    """
    mock_system.current_time = 1000

    assert scheduler.estimate_total_wait_time(
        elevators[0]
    ) == 0


def test_passenger_request_at_current_time(
    scheduler,
    elevators
):
    """
    A passenger who just requested service has
    zero elapsed waiting time.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 100, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 0


def test_all_passengers_requested_at_current_time(
    scheduler,
    elevators
):
    """
    All newly arrived passengers contribute zero
    elapsed waiting time.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 100, "up")
    add_waiting_passenger(elevator, 5, 100, "up")
    add_waiting_passenger(elevator, 15, 100, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 0


# ========================================================
# Cost function
# ========================================================

def test_cost_delegates_to_estimate_total_wait_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() delegates to the estimator
    with the evaluated elevator.
    """
    estimate = Mock(return_value=42)

    monkeypatch.setattr(
        scheduler,
        "estimate_total_wait_time",
        estimate
    )

    result = scheduler.cost(
        elevators[0],
        passenger
    )

    assert result == 42
    estimate.assert_called_once_with(elevators[0])


def test_cost_ignores_new_passenger(
    scheduler,
    elevators
):
    """
    Incoming passengers are excluded until System
    registers them in the waiting collection.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")

    assert scheduler.cost(
        elevator,
        make_passenger(0)
    ) == 20

    assert scheduler.cost(
        elevator,
        make_passenger(100)
    ) == 20


# ========================================================
# Elevator selection
# ========================================================

def test_select_elevator_with_smallest_total_wait(
    scheduler,
    elevators,
    passenger
):
    """
    Select the elevator with the smallest accumulated wait.

    Elevator 0: 60
    Elevator 1: 15
    Elevator 2: 40

    Expected: Elevator 1.
    """
    add_waiting_passenger(elevators[0], 5, 60, "up")
    add_waiting_passenger(elevators[0], 8, 80, "up")

    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[1], 15, 95, "down")

    add_waiting_passenger(elevators[2], 5, 75, "up")
    add_waiting_passenger(elevators[2], 15, 85, "down")

    assert scheduler.select_elevator(passenger) is elevators[1]


def test_select_empty_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    An elevator with no waiting passengers is preferred
    over elevators with positive waiting-time costs.
    """
    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 80, "up")

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger
):
    """
    Equal costs select the first eligible elevator.
    """
    for elevator in elevators:
        add_waiting_passenger(elevator, 5, 80, "up")

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_tie_uses_eligible_order(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Tie-breaking follows System.eligible_elevators()
    ordering rather than elevator ID.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


# ========================================================
# Eligibility-aware scheduling
# ========================================================

def test_only_eligible_elevators_considered(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Ineligible elevators cannot be selected,
    even if their cost is lower.
    """
    add_waiting_passenger(elevators[1], 5, 70, "up")
    add_waiting_passenger(elevators[2], 5, 90, "up")

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_eligibility_checked_for_each_request(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify eligibility is checked separately
    for each incoming passenger.
    """
    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3")
    ]

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]],
        [elevators[1]]
    ]

    selected = [
        scheduler.select_elevator(p)
        for p in passengers
    ]

    assert selected == [
        elevators[0],
        elevators[2],
        elevators[1]
    ]

    assert mock_system.eligible_elevators.call_count == 3


def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that no eligible elevators raises ValueError.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


# ========================================================
# State preservation
# ========================================================

def test_estimation_does_not_remove_passengers(
    scheduler,
    elevators
):
    """
    Estimating waiting time must not remove or
    reorder passengers.
    """
    elevator = elevators[0]

    up = add_waiting_passenger(elevator, 5, 80, "up")
    down = add_waiting_passenger(elevator, 15, 60, "down")

    original_up = list(elevator.waiting_up.get(5))
    original_down = list(elevator.waiting_down.get(15))

    scheduler.estimate_total_wait_time(elevator)

    assert list(elevator.waiting_up.get(5)) == original_up
    assert list(elevator.waiting_down.get(15)) == original_down

    assert elevator.waiting_up.get(5)[0] is up
    assert elevator.waiting_down.get(15)[0] is down


def test_selection_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Selection must not register the incoming passenger.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_selection_does_not_modify_elevator_state(
    scheduler,
    elevators,
    passenger
):
    """
    Elevator positions and directions remain unchanged
    during scheduler selection.
    """
    for i, elevator in enumerate(elevators):
        elevator.current_floor = i * 10
        elevator.direction = 0

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    scheduler.select_elevator(passenger)

    assert [
        (e.current_floor, e.direction)
        for e in elevators
    ] == original_states


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Repeated selection produces the same result
    when System and elevator states are unchanged.
    """
    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 70, "up")

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[1]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger
):
    """
    Independent scheduler objects attached to the same
    System should make identical selections.
    """
    scheduler1 = EstimatedTotalWaitTimeScheduler()
    scheduler2 = EstimatedTotalWaitTimeScheduler()

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 70, "up")

    assert scheduler1.select_elevator(passenger) is elevators[1]
    assert scheduler2.select_elevator(passenger) is elevators[1]


# ========================================================
# Reset behavior
# ========================================================

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    The stateless scheduler inherits BaseScheduler.reset().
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
    Reset preserves the attached System reference.
    """
    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets do not change scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


# ========================================================
# Additional edge cases
# ========================================================

def test_floor_order_does_not_affect_total(
    scheduler,
    elevators
):
    """
    Total waiting time is independent of pickup-floor order.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 18, 80, "up")
    add_waiting_passenger(elevator, 2, 95, "up")
    add_waiting_passenger(elevator, 10, 20, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 105


def test_total_waiting_time_after_passenger_removed(
    scheduler,
    elevators
):
    """
    Removing a passenger immediately reduces the cost.

    This verifies that waiting times are not cached.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 5, 80, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 60

    elevator.waiting_up.pop_next(5)

    assert scheduler.estimate_total_wait_time(elevator) == 20


def test_total_waiting_time_after_new_passenger_added(
    scheduler,
    elevators
):
    """
    Adding a waiting passenger immediately increases cost.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 20

    add_waiting_passenger(elevator, 10, 50, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 70


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_unattached():
    """
    Verify that construction requires no System argument.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()

    assert scheduler.system is None


def test_set_system_attaches_original_reference(mock_system):
    """
    Verify that set_system() stores the original System.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    None is not a valid System attachment.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    A scheduler already attached to one System cannot
    be attached to another.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()
    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_preserves_state(mock_system):
    """
    Reattaching the same System is idempotent.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()
    scheduler.set_system(mock_system)

    original = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original


def test_selection_after_deferred_attachment(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that an attached scheduler can select
    the eligible elevator with the lowest total wait.
    """
    scheduler = EstimatedTotalWaitTimeScheduler()
    scheduler.set_system(mock_system)

    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 70, "up")

    assert scheduler.select_elevator(passenger) is elevators[1]
