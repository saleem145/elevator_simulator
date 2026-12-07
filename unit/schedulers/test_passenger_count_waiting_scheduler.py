from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.passenger_count_waiting_scheduler import (
    PassengerCountWaitingScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators backed by real
    PassengerCollection instances.

    Each elevator has:
      - Waiting upward passengers.
      - Waiting downward passengers.
      - Onboard upward passengers.
      - Onboard downward passengers.

    The waiting passenger count is calculated dynamically.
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

        elevator.waiting_passenger_count.side_effect = count_waiting

        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System.

    All elevators are eligible by default.
    """
    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture(params=[True, False], ids=["normalized", "absolute"])
def normalize(request):
    """
    Execute tests in both normalization modes.

    True:
        cost = waiting_count / capacity

    False:
        cost = waiting_count
    """
    return request.param


@pytest.fixture
def scheduler(mock_system, normalize):
    """
    Create a scheduler using the requested
    normalization mode.

    System is attached separately.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger():
    """Create an incoming passenger request."""
    return Mock(id="NEW")


# ========================================================
# Helpers
# ========================================================

def add_waiting(elevator, count, direction="up", floor=5):
    """
    Add passengers to an elevator's waiting queue.

    Passengers are grouped by pickup floor.
    """
    if direction == "up":
        collection = elevator.waiting_up
    elif direction == "down":
        collection = elevator.waiting_down
    else:
        raise ValueError("Invalid passenger direction")

    passengers = []

    for i in range(count):
        p = Mock(id=f"W{i}")
        collection.add(floor, p)
        passengers.append(p)

    return passengers


def add_onboard(elevator, count, direction="up", floor=10):
    """
    Add passengers to an onboard collection.

    Onboard passengers must not contribute to
    waiting passenger cost.
    """
    if direction == "up":
        collection = elevator.travelling_up
    elif direction == "down":
        collection = elevator.travelling_down
    else:
        raise ValueError("Invalid passenger direction")

    for i in range(count):
        collection.add(floor, Mock(id=f"O{i}"))


def expected_cost(count, capacity, normalize):
    """
    Calculate the expected scheduler cost.

    Normalized:
        count / capacity

    Unnormalized:
        count
    """
    if normalize:
        return count / capacity

    return count


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system, normalize):
    """
    Verify inheritance, configuration and System attachment.
    """
    assert isinstance(scheduler, PassengerCountWaitingScheduler)
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.normalize is normalize
    assert scheduler.system is mock_system


def test_normalization_enabled_by_default():
    """
    Verify that the default normalization mode is True.
    """
    scheduler = PassengerCountWaitingScheduler()

    assert scheduler.normalize is True
    assert scheduler.system is None


def test_inherits_select_elevator(scheduler):
    """
    Verify that minimum-cost elevator selection
    is inherited from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_cost(scheduler):
    """
    Verify that the concrete scheduler implements cost().
    """
    assert (
        scheduler.cost.__func__
        is PassengerCountWaitingScheduler.cost
    )


# ========================================================
# System attachment
# ========================================================

def test_constructor_starts_without_system(normalize):
    """
    Construction must not require a System.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system, normalize):
    """
    set_system() must preserve the original System object.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none(normalize):
    """
    None is not a valid System reference.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    with pytest.raises(ValueError, match="System cannot be None"):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system, normalize):
    """
    A scheduler cannot be attached to two different Systems.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system, normalize):
    """
    Reattaching the same System must preserve configuration.
    """
    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state


# ========================================================
# Cost calculations
# ========================================================

@pytest.mark.parametrize("count", [0, 1, 2, 3, 4, 8, 12])
def test_cost_equals_expected_value(
    scheduler, elevators, passenger, normalize, count
):
    """
    Verify absolute and normalized waiting passenger counts.

    The elevator capacity is four.
    """
    elevator = elevators[0]

    add_waiting(elevator, count)

    expected = expected_cost(
        count,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


def test_empty_elevator_cost_zero(
    scheduler, elevators, passenger
):
    """
    An elevator with no waiting passengers has zero cost.
    """
    assert scheduler.cost(elevators[0], passenger) == 0


@pytest.mark.parametrize(
    "up_count,down_count",
    [
        (3, 0),
        (0, 4),
        (3, 2),
        (5, 5),
    ]
)
def test_counts_both_directions(
    scheduler,
    elevators,
    passenger,
    normalize,
    up_count,
    down_count
):
    """
    Waiting passengers in both directions contribute
    to the cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, up_count, "up")
    add_waiting(elevator, down_count, "down")

    count = up_count + down_count

    expected = expected_cost(
        count,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


def test_multiple_pickup_floors(
    scheduler, elevators, passenger, normalize
):
    """
    All waiting passengers are counted regardless
    of pickup floor.
    """
    elevator = elevators[0]

    add_waiting(elevator, 2, "up", 5)
    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 1, "down", 15)

    expected = expected_cost(
        6, elevator.capacity, normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


def test_multiple_passengers_same_floor(
    scheduler, elevators, passenger, normalize
):
    """
    Count passengers rather than distinct pickup floors.
    """
    elevator = elevators[0]

    add_waiting(elevator, 5, "up", 7)

    assert elevator.waiting_up.count(7) == 5

    expected = expected_cost(
        5, elevator.capacity, normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


def test_same_floor_both_directions(
    scheduler, elevators, passenger, normalize
):
    """
    Passengers at the same floor travelling in
    opposite directions are counted separately.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 2, "down", 10)

    expected = expected_cost(
        5, elevator.capacity, normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


# ========================================================
# Onboard passenger exclusion
# ========================================================

def test_onboard_passengers_not_counted(
    scheduler, elevators, passenger
):
    """
    Onboard passengers must not affect waiting cost.
    """
    elevator = elevators[0]

    add_onboard(elevator, 5, "up")
    add_onboard(elevator, 3, "down")

    assert scheduler.cost(elevator, passenger) == 0


def test_waiting_and_onboard_passengers(
    scheduler, elevators, passenger, normalize
):
    """
    Only waiting passengers contribute to the cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, 4, "up")
    add_onboard(elevator, 7, "down")

    expected = expected_cost(
        4, elevator.capacity, normalize
    )

    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


def test_new_passenger_not_counted(
    scheduler, elevators, normalize
):
    """
    The incoming passenger is not included until
    System registers them.
    """
    elevator = elevators[0]

    add_waiting(elevator, 2)

    expected = expected_cost(
        2, elevator.capacity, normalize
    )

    assert scheduler.cost(
        elevator, Mock(id="NEW1")
    ) == pytest.approx(expected)

    assert scheduler.cost(
        elevator, Mock(id="NEW2")
    ) == pytest.approx(expected)


# ========================================================
# Capacity normalization
# ========================================================

@pytest.mark.parametrize(
    "count,capacity,expected",
    [
        (0, 4, 0.0),
        (1, 4, 0.25),
        (2, 4, 0.5),
        (4, 4, 1.0),
        (8, 4, 2.0),
        (3, 6, 0.5),
        (3, 12, 0.25),
    ]
)
def test_normalized_cost(
    elevators, passenger, count, capacity, expected
):
    """
    Verify waiting_count / capacity.

    Normalized waiting count can exceed one because
    an elevator can have more waiting passengers
    than available capacity.
    """
    elevator = elevators[0]
    elevator.capacity = capacity

    add_waiting(elevator, count)

    scheduler = PassengerCountWaitingScheduler(
        normalize=True
    )

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "count,capacity",
    [
        (0, 4),
        (1, 4),
        (2, 8),
        (8, 4),
        (12, 100),
    ]
)
def test_unnormalized_cost(
    elevators, passenger, count, capacity
):
    """
    When normalization is disabled, cost is
    independent of elevator capacity.
    """
    elevator = elevators[0]
    elevator.capacity = capacity

    add_waiting(elevator, count)

    scheduler = PassengerCountWaitingScheduler(
        normalize=False
    )

    assert scheduler.cost(elevator, passenger) == count


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_normalized_cost_rejects_invalid_capacity(
    elevators, passenger, capacity
):
    """
    Normalization requires strictly positive capacity.
    """
    elevator = elevators[0]
    elevator.capacity = capacity

    add_waiting(elevator, 2)

    scheduler = PassengerCountWaitingScheduler(
        normalize=True
    )

    with pytest.raises(
        ValueError,
        match="Elevator capacity must be positive"
    ):
        scheduler.cost(elevator, passenger)


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_unnormalized_cost_ignores_invalid_capacity(
    elevators, passenger, capacity
):
    """
    Absolute-count mode does not divide by capacity.
    """
    elevator = elevators[0]
    elevator.capacity = capacity

    add_waiting(elevator, 2)

    scheduler = PassengerCountWaitingScheduler(
        normalize=False
    )

    assert scheduler.cost(elevator, passenger) == 2


def test_normalized_cost_responds_to_capacity_changes(
    elevators, passenger
):
    """
    Changing capacity changes normalized cost,
    without changing the number of waiting passengers.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3)

    scheduler = PassengerCountWaitingScheduler(
        normalize=True
    )

    elevator.capacity = 6

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(0.5)

    elevator.capacity = 12

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(0.25)


# ========================================================
# Cost delegation
# ========================================================

def test_cost_calls_waiting_passenger_count(
    scheduler, elevators, passenger, normalize
):
    """
    Verify that cost() calls waiting_passenger_count()
    exactly once.
    """
    elevator = elevators[0]

    elevator.waiting_passenger_count.side_effect = None
    elevator.waiting_passenger_count.return_value = 7
    elevator.waiting_passenger_count.reset_mock()

    result = scheduler.cost(elevator, passenger)

    expected = expected_cost(
        7, elevator.capacity, normalize
    )

    assert result == pytest.approx(expected)

    elevator.waiting_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler, elevators, passenger
):
    """
    The incoming passenger is not inspected
    during waiting-count cost calculation.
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
    With equal capacities, both modes select
    the elevator with the fewest waiting passengers.
    """
    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 2)
    add_waiting(elevators[2], 4)

    assert scheduler.select_elevator(passenger) is elevators[1]


def test_select_empty_elevator(
    scheduler, elevators, passenger
):
    """
    An elevator with no waiting passengers
    is preferred over elevators with pending pickups.
    """
    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 3)

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_all_empty_elevators_select_first(
    scheduler, elevators, passenger
):
    """
    All-zero costs select the first eligible elevator.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]


def test_tie_uses_eligible_order(
    scheduler, mock_system, elevators, passenger
):
    """
    Ties are resolved using eligible elevator order.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


@pytest.mark.parametrize(
    "normalize,expected_id",
    [
        (True, 1),
        (False, 0),
    ]
)
def test_normalization_changes_elevator_selection(
    mock_system, elevators, passenger, normalize, expected_id
):
    """
    A larger elevator can win on normalized cost
    despite having more waiting passengers.

    Elevator 0:
        2 waiting / capacity 4 = 0.5

    Elevator 1:
        3 waiting / capacity 10 = 0.3

    Elevator 2:
        5 waiting / capacity 8 = 0.625

    Absolute mode selects elevator 0.
    Normalized mode selects elevator 1.
    """
    elevators[0].capacity = 4
    elevators[1].capacity = 10
    elevators[2].capacity = 8

    add_waiting(elevators[0], 2)
    add_waiting(elevators[1], 3)
    add_waiting(elevators[2], 5)

    scheduler = PassengerCountWaitingScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[expected_id]


def test_only_eligible_elevators_considered(
    scheduler, mock_system, elevators, passenger
):
    """
    Ineligible elevators cannot be selected.
    """
    add_waiting(elevators[1], 5)
    add_waiting(elevators[2], 2)

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_no_eligible_elevators(
    scheduler, mock_system, passenger
):
    """
    No eligible elevators must raise ValueError.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


# ========================================================
# Dynamic queue changes
# ========================================================

def test_cost_after_passenger_pickup(
    scheduler, elevators, passenger, normalize
):
    """
    Removing a waiting passenger immediately
    reduces cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3)

    expected_before = expected_cost(
        3, elevator.capacity, normalize
    )

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(expected_before)

    elevator.waiting_up.pop_next(5)

    expected_after = expected_cost(
        2, elevator.capacity, normalize
    )

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(expected_after)


def test_cost_after_new_passenger_added(
    scheduler, elevators, passenger, normalize
):
    """
    Adding waiting passengers immediately increases cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, 2)

    expected_before = expected_cost(
        2, elevator.capacity, normalize
    )

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(expected_before)

    add_waiting(elevator, 1)

    expected_after = expected_cost(
        3, elevator.capacity, normalize
    )

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(expected_after)


# ========================================================
# State preservation and reset
# ========================================================

def test_selection_does_not_register_passenger(
    scheduler, elevators, passenger
):
    """
    Passenger registration remains System's responsibility.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_cost_does_not_modify_passenger_collections(
    scheduler, elevators, passenger
):
    """
    Cost evaluation must not modify waiting
    or onboard passenger collections.
    """
    elevator = elevators[0]

    add_waiting(elevator, 3)
    add_onboard(elevator, 2)

    waiting_before = elevator.waiting_up.count()
    onboard_before = elevator.travelling_up.count()

    scheduler.cost(elevator, passenger)

    assert elevator.waiting_up.count() == waiting_before
    assert elevator.travelling_up.count() == onboard_before


def test_reset_inherited_from_base_scheduler(scheduler):
    """
    Verify the scheduler inherits BaseScheduler.reset().
    """
    assert scheduler.reset.__func__ is BaseScheduler.reset


def test_reset_preserves_configuration(
    scheduler, mock_system, normalize
):
    """
    Reset must preserve the System reference
    and normalization configuration.
    """
    scheduler.reset()

    assert scheduler.system is mock_system
    assert scheduler.normalize is normalize


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets must not change scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state
