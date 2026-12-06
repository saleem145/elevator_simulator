from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.waiting_passenger_count_scheduler import (
    WaitingPassengerCountScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with real passenger
    collections.

    Each elevator maintains four independent collections:
      - waiting_up
      - waiting_down
      - travelling_up
      - travelling_down

    waiting_passenger_count() is backed by the real
    collections, so changes to passenger queues are
    reflected in the cost immediately.
    """
    result = []

    for elevator_id in range(3):
        elevator = Mock()
        elevator.id = elevator_id
        elevator.capacity = 4

        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()

        elevator.travelling_up = PassengerCollection()
        elevator.travelling_down = PassengerCollection()

        def count_waiting(e=elevator):
            return (
                e.waiting_up.count()
                + e.waiting_down.count()
            )

        elevator.waiting_passenger_count.side_effect = (
            count_waiting
        )

        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System.

    All elevators are eligible by default.
    Individual tests can override the eligible list.
    """
    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a new scheduler for each test.

    The constructor is inherited from BaseScheduler.
    """
    return WaitingPassengerCountScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.

    The scheduler does not inspect passenger attributes.
    """
    return Mock(id="NEW")


# ========================================================
# Test helpers
# ========================================================

def add_waiting(elevator, count, direction="up", floor=5):
    """
    Add count passengers to the specified waiting queue.

    Passengers are grouped by pickup floor.

    Returns the passengers added to the collection.
    """
    collection = (
        elevator.waiting_up
        if direction == "up"
        else elevator.waiting_down
    )

    passengers = []

    for i in range(count):
        p = Mock(id=f"W{i}")
        collection.add(floor, p)
        passengers.append(p)

    return passengers


def add_onboard(elevator, count, direction="up", floor=10):
    """
    Add passengers to an onboard collection.

    Onboard passengers must not affect waiting-count cost.
    """
    collection = (
        elevator.travelling_up
        if direction == "up"
        else elevator.travelling_down
    )

    for i in range(count):
        collection.add(floor, Mock(id=f"O{i}"))


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify the scheduler inherits from both base classes
    and retains the original System reference.
    """
    assert isinstance(
        scheduler,
        WaitingPassengerCountScheduler
    )
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system


def test_inherits_select_elevator(scheduler):
    """
    Verify that elevator selection is inherited from
    CostBasedScheduler rather than duplicated.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_cost(scheduler):
    """
    Verify that cost() is implemented by the concrete
    scheduler, satisfying the abstract interface.
    """
    assert (
        scheduler.cost.__func__
        is WaitingPassengerCountScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


# ========================================================
# Cost calculation
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler, elevators, passenger
):
    """
    An elevator with no waiting passengers has cost zero.
    """
    assert scheduler.cost(elevators[0], passenger) == 0


@pytest.mark.parametrize(
    "count",
    [0, 1, 2, 3, 4, 8, 12],
)
def test_cost_equals_waiting_count(
    scheduler, elevators, passenger, count
):
    """
    Verify cost equals the total waiting passenger count.

    The scheduler does not enforce capacity constraints.
    """
    elevator = elevators[0]
    add_waiting(elevator, count)

    assert scheduler.cost(elevator, passenger) == count


def test_counts_upward_passengers(
    scheduler, elevators, passenger
):
    """
    Upward waiting passengers contribute to cost.
    """
    elevator = elevators[0]
    add_waiting(elevator, 3, "up")

    assert scheduler.cost(elevator, passenger) == 3


def test_counts_downward_passengers(
    scheduler, elevators, passenger
):
    """
    Downward waiting passengers contribute to cost.
    """
    elevator = elevators[0]
    add_waiting(elevator, 4, "down")

    assert scheduler.cost(elevator, passenger) == 4


def test_counts_both_directions(
    scheduler, elevators, passenger
):
    """
    The cost includes waiting passengers in both directions.

    Up: 3
    Down: 2
    Total: 5
    """
    elevator = elevators[0]

    add_waiting(elevator, 3, "up")
    add_waiting(elevator, 2, "down")

    assert scheduler.cost(elevator, passenger) == 5


def test_multiple_pickup_floors(
    scheduler, elevators, passenger
):
    """
    Passengers waiting at different floors are all counted.
    """
    elevator = elevators[0]

    add_waiting(elevator, 2, "up", 5)
    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 1, "down", 15)

    assert scheduler.cost(elevator, passenger) == 6


def test_multiple_passengers_same_floor(
    scheduler, elevators, passenger
):
    """
    Count passengers, not distinct pickup floors.
    """
    elevator = elevators[0]

    add_waiting(elevator, 5, "up", 7)

    assert elevator.waiting_up.count(7) == 5
    assert scheduler.cost(elevator, passenger) == 5


def test_same_floor_both_directions(
    scheduler, elevators, passenger
):
    """
    Passengers at the same floor travelling in opposite
    directions are counted independently.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 2, "down", 10)

    assert scheduler.cost(elevator, passenger) == 5


# ========================================================
# Exclusion of onboard passengers
# ========================================================

def test_onboard_passengers_not_counted(
    scheduler, elevators, passenger
):
    """
    Onboard passengers do not contribute to the cost.
    """
    elevator = elevators[0]

    add_onboard(elevator, 5, "up")
    add_onboard(elevator, 3, "down")

    assert scheduler.cost(elevator, passenger) == 0


def test_waiting_and_onboard_passengers(
    scheduler, elevators, passenger
):
    """
    Only waiting passengers contribute when both
    waiting and onboard passengers are present.
    """
    elevator = elevators[0]

    add_waiting(elevator, 4, "up")
    add_onboard(elevator, 7, "down")

    assert scheduler.cost(elevator, passenger) == 4


def test_new_passenger_not_counted(scheduler, elevators):
    """
    The incoming passenger does not affect cost until
    System registers them in the waiting collection.
    """
    elevator = elevators[0]
    add_waiting(elevator, 2)

    assert scheduler.cost(elevator, Mock(id="A")) == 2
    assert scheduler.cost(elevator, Mock(id="B")) == 2


# ========================================================
# Capacity independence
# ========================================================

def test_cost_independent_of_capacity(
    scheduler, elevators, passenger
):
    """
    The scheduler counts waiting passengers without
    normalizing by elevator capacity.
    """
    elevator = elevators[0]
    add_waiting(elevator, 3)

    elevator.capacity = 100
    assert scheduler.cost(elevator, passenger) == 3

    elevator.capacity = 4
    assert scheduler.cost(elevator, passenger) == 3


# ========================================================
# Delegation
# ========================================================

def test_cost_calls_waiting_passenger_count(
    scheduler, elevators, passenger
):
    """
    Verify cost() calls waiting_passenger_count()
    exactly once and forwards its return value.
    """
    elevator = elevators[0]

    elevator.waiting_passenger_count.side_effect = None
    elevator.waiting_passenger_count.return_value = 7
    elevator.waiting_passenger_count.reset_mock()

    result = scheduler.cost(elevator, passenger)

    assert result == 7
    elevator.waiting_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler, elevators, passenger
):
    """
    The incoming passenger's attributes are not accessed.
    """
    scheduler.cost(elevators[0], passenger)

    assert passenger.mock_calls == []


# ========================================================
# Elevator selection
# ========================================================

def test_select_fewest_waiting_passengers(
    scheduler, elevators, passenger
):
    """
    Select the eligible elevator with the fewest
    waiting passengers.

    Elevator 0: 5
    Elevator 1: 2
    Elevator 2: 4

    Expected: Elevator 1
    """
    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 2)
    add_waiting(elevators[2], 4)

    assert scheduler.select_elevator(passenger) is elevators[1]


def test_select_empty_elevator(
    scheduler, elevators, passenger
):
    """
    An elevator with no waiting passengers is preferred
    over elevators with pending pickup requests.
    """
    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 3)

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_all_empty_elevators_select_first(
    scheduler, elevators, passenger
):
    """
    When all costs are zero, select the first eligible
    elevator.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]


def test_select_first_elevator_on_tie(
    scheduler, elevators, passenger
):
    """
    Equal waiting counts are resolved by eligible order.
    """
    for elevator in elevators:
        add_waiting(elevator, 3)

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_tie_uses_eligible_order(
    scheduler, mock_system, elevators, passenger
):
    """
    Tie-breaking follows the order returned by
    System.eligible_elevators().
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


# ========================================================
# Eligibility
# ========================================================

def test_only_eligible_elevators_considered(
    scheduler, mock_system, elevators, passenger
):
    """
    Ineligible elevators cannot be selected, even when
    they have a lower cost.
    """
    add_waiting(elevators[1], 5)
    add_waiting(elevators[2], 2)

    # Elevator 0 has cost zero but is ineligible.
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_eligibility_checked_for_each_request(
    scheduler, mock_system, elevators
):
    """
    Eligibility is retrieved separately for every request.
    """
    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3"),
    ]

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]],
        [elevators[1]],
    ]

    selected = [
        scheduler.select_elevator(p)
        for p in passengers
    ]

    assert selected == [
        elevators[0],
        elevators[2],
        elevators[1],
    ]

    assert mock_system.eligible_elevators.call_count == 3


def test_no_eligible_elevators(
    scheduler, mock_system, passenger
):
    """
    The inherited selection algorithm raises ValueError
    when no elevators are eligible.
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

def test_selection_does_not_register_passenger(
    scheduler, elevators, passenger
):
    """
    Scheduler selection must not register the incoming
    passenger with any elevator.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_selection_does_not_modify_elevator_state(
    scheduler, elevators, passenger
):
    """
    Selection must not modify elevator position or direction.
    """
    for i, elevator in enumerate(elevators):
        elevator.current_floor = i * 10
        elevator.direction = 0

    original = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    scheduler.select_elevator(passenger)

    assert [
        (e.current_floor, e.direction)
        for e in elevators
    ] == original


def test_cost_does_not_modify_passenger_collections(
    scheduler, elevators, passenger
):
    """
    Cost evaluation must not remove passengers from
    waiting or onboard collections.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3)
    add_onboard(elevator, 2)

    waiting_before = elevator.waiting_up.count()
    onboard_before = elevator.travelling_up.count()

    scheduler.cost(elevator, passenger)

    assert elevator.waiting_up.count() == waiting_before
    assert elevator.travelling_up.count() == onboard_before


# ========================================================
# Dynamic queue changes
# ========================================================

def test_cost_after_passenger_pickup(
    scheduler, elevators, passenger
):
    """
    Removing a waiting passenger reduces cost immediately.
    No passenger counts should be cached.
    """
    elevator = elevators[0]
    add_waiting(elevator, 3)

    assert scheduler.cost(elevator, passenger) == 3

    elevator.waiting_up.pop_next(5)

    assert scheduler.cost(elevator, passenger) == 2


def test_cost_after_new_passenger_added(
    scheduler, elevators, passenger
):
    """
    Adding a waiting passenger immediately increases cost.
    """
    elevator = elevators[0]
    add_waiting(elevator, 2)

    assert scheduler.cost(elevator, passenger) == 2

    add_waiting(elevator, 1)

    assert scheduler.cost(elevator, passenger) == 3


def test_waiting_count_independent_of_floor_order(
    scheduler, elevators, passenger
):
    """
    Cost depends on passenger count, not pickup-floor order.
    """
    elevator = elevators[0]

    add_waiting(elevator, 2, "up", 18)
    add_waiting(elevator, 1, "up", 5)
    add_waiting(elevator, 3, "down", 10)

    assert scheduler.cost(elevator, passenger) == 6


# ========================================================
# Determinism
# ========================================================

def test_repeated_selection_same_state(
    scheduler, elevators, passenger
):
    """
    Repeated selection produces the same result when
    elevator state and eligibility are unchanged.
    """
    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 1)
    add_waiting(elevators[2], 3)

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[1]


def test_independent_scheduler_instances(
    mock_system, elevators, passenger
):
    """
    Separate scheduler instances produce identical
    selections when given identical System state.
    """
    scheduler1 = WaitingPassengerCountScheduler(mock_system)
    scheduler2 = WaitingPassengerCountScheduler(mock_system)

    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 1)
    add_waiting(elevators[2], 3)

    assert scheduler1.select_elevator(passenger) is elevators[1]
    assert scheduler2.select_elevator(passenger) is elevators[1]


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
    scheduler, mock_system
):
    """
    Reset must preserve the original System reference.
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
