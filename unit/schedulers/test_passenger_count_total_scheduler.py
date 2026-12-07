from abc import ABC
from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler

from src.schedulers.passenger_count_onboard_scheduler import (
    PassengerCountOnboardScheduler
)
from src.schedulers.passenger_count_waiting_scheduler import (
    PassengerCountWaitingScheduler
)
from src.schedulers.passenger_count_total_scheduler import (
    PassengerCountTotalScheduler
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators backed by real
    PassengerCollection instances.

    Each elevator maintains four collections:

      - travelling_up
      - travelling_down
      - waiting_up
      - waiting_down

    The passenger count methods calculate their values
    dynamically from these collections.

    This allows tests to verify changes in cost when
    passengers board, arrive, or are assigned.
    """

    result = []

    for elevator_id in range(3):

        elevator = Mock()

        elevator.id = elevator_id
        elevator.capacity = 4

        elevator.travelling_up = PassengerCollection()
        elevator.travelling_down = PassengerCollection()

        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()

        # Bind elevator using a default argument to avoid
        # late-binding closure behavior.
        def count_onboard(e=elevator):
            return (
                e.travelling_up.count()
                + e.travelling_down.count()
            )

        def count_waiting(e=elevator):
            return (
                e.waiting_up.count()
                + e.waiting_down.count()
            )

        elevator.travelling_passenger_count.side_effect = (
            count_onboard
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

    Individual tests can override eligible_elevators()
    to simulate restricted elevator configurations.
    """

    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture(params=[True, False], ids=["normalized", "absolute"])
def normalize(request):
    """
    Run parameterized tests in both normalization modes.

    normalize=True:
        cost = total_passenger_count / capacity

    normalize=False:
        cost = total_passenger_count
    """

    return request.param


@pytest.fixture
def scheduler(mock_system, normalize):
    """
    Construct a scheduler using the requested
    normalization mode.

    System is attached separately using set_system().
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.

    PassengerCountTotalScheduler does not inspect
    passenger attributes when calculating cost.
    """

    return Mock(id="NEW")


# ========================================================
# Helper functions
# ========================================================

def add_onboard(
    elevator,
    count,
    direction="up",
    floor=10
):
    """
    Add passengers to an onboard collection.

    Passengers are grouped by destination floor.

    Args:
        elevator:
            Elevator receiving passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        floor:
            Passenger destination floor.

    Returns:
        List of passengers added.
    """

    if direction == "up":
        collection = elevator.travelling_up

    elif direction == "down":
        collection = elevator.travelling_down

    else:
        raise ValueError("Invalid passenger direction")

    passengers = []

    for i in range(count):

        passenger = Mock(id=f"O{i}")

        collection.add(floor, passenger)

        passengers.append(passenger)

    return passengers


def add_waiting(
    elevator,
    count,
    direction="up",
    floor=5
):
    """
    Add passengers to an elevator's waiting collection.

    Passengers are grouped by pickup floor.

    Args:
        elevator:
            Elevator receiving waiting passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        floor:
            Passenger pickup floor.

    Returns:
        List of passengers added.
    """

    if direction == "up":
        collection = elevator.waiting_up

    elif direction == "down":
        collection = elevator.waiting_down

    else:
        raise ValueError("Invalid passenger direction")

    passengers = []

    for i in range(count):

        passenger = Mock(id=f"W{i}")

        collection.add(floor, passenger)

        passengers.append(passenger)

    return passengers


def expected_cost(onboard, waiting, capacity, normalize):
    """
    Calculate the expected total passenger-count cost.

    When normalize=True:

        cost = (onboard + waiting) / capacity

    Otherwise:

        cost = onboard + waiting
    """

    total = onboard + waiting

    if normalize:
        return total / capacity

    return total


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system, normalize):
    """
    Verify that the scheduler:

      - Inherits from both passenger-count schedulers.
      - Inherits from CostBasedScheduler.
      - Inherits from BaseScheduler.
      - Retains the normalization configuration.
      - Retains the System reference.
    """

    assert isinstance(
        scheduler,
        PassengerCountTotalScheduler
    )

    assert isinstance(
        scheduler,
        PassengerCountOnboardScheduler
    )

    assert isinstance(
        scheduler,
        PassengerCountWaitingScheduler
    )

    assert isinstance(
        scheduler,
        CostBasedScheduler
    )

    assert isinstance(
        scheduler,
        BaseScheduler
    )

    assert scheduler.normalize is normalize
    assert scheduler.system is mock_system


def test_normalization_enabled_by_default():
    """
    Verify that normalization defaults to True.
    """

    scheduler = PassengerCountTotalScheduler()

    assert scheduler.normalize is True
    assert scheduler.system is None


def test_constructor_accepts_both_modes(normalize):
    """
    Verify that both normalization modes can
    be explicitly configured.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    assert scheduler.normalize is normalize


def test_method_resolution_order():
    """
    Verify Python's method resolution order.

    Both parent schedulers share CostBasedScheduler,
    which inherits from BaseScheduler and ABC.

    The diamond inheritance hierarchy must resolve
    each shared base class exactly once.
    """

    assert PassengerCountTotalScheduler.__mro__ == (
        PassengerCountTotalScheduler,
        PassengerCountOnboardScheduler,
        PassengerCountWaitingScheduler,
        CostBasedScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_inherits_select_elevator(scheduler):
    """
    Verify that elevator selection is inherited
    from CostBasedScheduler.

    The total-count scheduler should not duplicate
    eligibility checks or minimum-cost selection.
    """

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_own_cost(scheduler):
    """
    Verify that the total-count scheduler overrides
    the parent cost() methods.
    """

    assert (
        scheduler.cost.__func__
        is PassengerCountTotalScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not PassengerCountOnboardScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not PassengerCountWaitingScheduler.cost
    )


def test_inherits_reset(scheduler):
    """
    Verify that reset() is inherited from BaseScheduler.
    """

    assert (
        scheduler.reset.__func__
        is BaseScheduler.reset
    )


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_without_system(normalize):
    """
    Verify that construction does not require System.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system, normalize):
    """
    Verify that set_system() retains the exact
    System instance supplied by the caller.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none(normalize):
    """
    Verify that None cannot be attached as System.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(
    mock_system,
    normalize
):
    """
    Verify that an attached scheduler cannot
    be attached to a different System.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(
    mock_system,
    normalize
):
    """
    Verify that attaching the same System repeatedly
    does not modify scheduler state.
    """

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state


# ========================================================
# Cost calculations
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler,
    elevators,
    passenger
):
    """
    An elevator with no assigned passengers
    must have cost zero.
    """

    assert scheduler.cost(
        elevators[0],
        passenger
    ) == 0


@pytest.mark.parametrize(
    "onboard,waiting",
    [
        (0, 0),
        (1, 0),
        (0, 1),
        (1, 1),
        (2, 3),
        (3, 2),
        (4, 4),
        (8, 12),
    ]
)
def test_cost_equals_total_passenger_count(
    scheduler,
    elevators,
    passenger,
    normalize,
    onboard,
    waiting
):
    """
    Verify that the cost includes both onboard
    and waiting passengers.

    Tests run with normalization enabled and disabled.
    """

    elevator = elevators[0]

    add_onboard(elevator, onboard)
    add_waiting(elevator, waiting)

    expected = expected_cost(
        onboard,
        waiting,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(expected)


def test_counts_all_four_collections(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Verify that passengers in all four collections
    contribute to total passenger count.

    travelling_up:   2
    travelling_down: 3
    waiting_up:      4
    waiting_down:    1

    Total: 10
    """

    elevator = elevators[0]

    add_onboard(elevator, 2, "up")
    add_onboard(elevator, 3, "down")

    add_waiting(elevator, 4, "up")
    add_waiting(elevator, 1, "down")

    expected = expected_cost(
        5,
        5,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(expected)


def test_multiple_pickup_and_destination_floors(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Verify that passenger counts are independent
    of pickup and destination floors.
    """

    elevator = elevators[0]

    add_onboard(elevator, 2, "up", 10)
    add_onboard(elevator, 1, "down", 2)

    add_waiting(elevator, 3, "up", 5)
    add_waiting(elevator, 2, "down", 15)

    expected = expected_cost(
        3,
        5,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(expected)


def test_multiple_passengers_same_floor(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Verify that multiple passengers assigned to
    the same floor are counted independently.
    """

    elevator = elevators[0]

    add_onboard(elevator, 3, "up", 10)
    add_waiting(elevator, 4, "up", 5)

    assert elevator.travelling_up.count(10) == 3
    assert elevator.waiting_up.count(5) == 4

    expected = expected_cost(
        3,
        4,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(expected)


def test_new_passenger_not_counted(
    scheduler,
    elevators,
    normalize
):
    """
    Verify that the incoming passenger does not
    contribute to cost until System assigns them.
    """

    elevator = elevators[0]

    add_onboard(elevator, 2)
    add_waiting(elevator, 3)

    expected = expected_cost(
        2,
        3,
        elevator.capacity,
        normalize
    )

    assert scheduler.cost(
        elevator,
        Mock(id="NEW1")
    ) == pytest.approx(expected)

    assert scheduler.cost(
        elevator,
        Mock(id="NEW2")
    ) == pytest.approx(expected)


# ========================================================
# Capacity normalization
# ========================================================

@pytest.mark.parametrize(
    "onboard,waiting,capacity,expected",
    [
        (0, 0, 4, 0.0),
        (1, 0, 4, 0.25),
        (0, 1, 4, 0.25),
        (1, 1, 4, 0.5),
        (2, 2, 4, 1.0),
        (2, 3, 4, 1.25),
        (3, 5, 8, 1.0),
        (4, 8, 6, 2.0),
    ]
)
def test_normalized_cost(
    elevators,
    passenger,
    onboard,
    waiting,
    capacity,
    expected
):
    """
    Verify normalized total passenger count.

    Normalized cost can exceed one because the
    number of assigned waiting passengers may
    exceed elevator capacity.
    """

    elevator = elevators[0]
    elevator.capacity = capacity

    add_onboard(elevator, onboard)
    add_waiting(elevator, waiting)

    scheduler = PassengerCountTotalScheduler(
        normalize=True
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(expected)


@pytest.mark.parametrize(
    "onboard,waiting,capacity",
    [
        (0, 0, 4),
        (1, 2, 4),
        (2, 3, 8),
        (4, 8, 6),
        (5, 10, 100),
    ]
)
def test_unnormalized_cost(
    elevators,
    passenger,
    onboard,
    waiting,
    capacity
):
    """
    Verify that absolute total passenger count
    is independent of elevator capacity.
    """

    elevator = elevators[0]
    elevator.capacity = capacity

    add_onboard(elevator, onboard)
    add_waiting(elevator, waiting)

    scheduler = PassengerCountTotalScheduler(
        normalize=False
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == onboard + waiting


@pytest.mark.parametrize(
    "capacity",
    [0, -1, -10]
)
def test_normalized_cost_rejects_invalid_capacity(
    elevators,
    passenger,
    capacity
):
    """
    Verify that normalization requires positive
    elevator capacity.
    """

    elevator = elevators[0]
    elevator.capacity = capacity

    add_onboard(elevator, 2)
    add_waiting(elevator, 3)

    scheduler = PassengerCountTotalScheduler(
        normalize=True
    )

    with pytest.raises(
        ValueError,
        match="Elevator capacity must be positive"
    ):
        scheduler.cost(elevator, passenger)


@pytest.mark.parametrize(
    "capacity",
    [0, -1, -10]
)
def test_unnormalized_cost_ignores_invalid_capacity(
    elevators,
    passenger,
    capacity
):
    """
    Absolute-count mode does not divide by
    elevator capacity.
    """

    elevator = elevators[0]
    elevator.capacity = capacity

    add_onboard(elevator, 2)
    add_waiting(elevator, 3)

    scheduler = PassengerCountTotalScheduler(
        normalize=False
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == 5


def test_normalized_cost_responds_to_capacity_changes(
    elevators,
    passenger
):
    """
    Verify that changing capacity changes
    normalized cost without changing passenger count.
    """

    elevator = elevators[0]

    add_onboard(elevator, 2)
    add_waiting(elevator, 4)

    scheduler = PassengerCountTotalScheduler(
        normalize=True
    )

    elevator.capacity = 6

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(1.0)

    elevator.capacity = 12

    assert scheduler.cost(
        elevator,
        passenger
    ) == pytest.approx(0.5)


# ========================================================
# Cost delegation
# ========================================================

def test_cost_calls_both_passenger_count_methods(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Verify that cost() calls:

      - travelling_passenger_count()
      - waiting_passenger_count()

    Each method must be called exactly once.
    """

    elevator = elevators[0]

    elevator.travelling_passenger_count.side_effect = None
    elevator.waiting_passenger_count.side_effect = None

    elevator.travelling_passenger_count.return_value = 3
    elevator.waiting_passenger_count.return_value = 5

    elevator.travelling_passenger_count.reset_mock()
    elevator.waiting_passenger_count.reset_mock()

    result = scheduler.cost(
        elevator,
        passenger
    )

    expected = expected_cost(
        3,
        5,
        elevator.capacity,
        normalize
    )

    assert result == pytest.approx(expected)

    elevator.travelling_passenger_count.assert_called_once_with()
    elevator.waiting_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the incoming passenger is not
    inspected when calculating cost.
    """

    scheduler.cost(
        elevators[0],
        passenger
    )

    assert passenger.mock_calls == []


# ========================================================
# Elevator selection
# ========================================================

def test_select_smallest_total_passenger_count(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the elevator with the smallest
    total assigned passenger count is selected.

    All elevators have equal capacity.

    Elevator 0:
        Onboard = 3
        Waiting = 4
        Total = 7

    Elevator 1:
        Onboard = 2
        Waiting = 1
        Total = 3

    Elevator 2:
        Onboard = 1
        Waiting = 5
        Total = 6

    Expected: Elevator 1.
    """

    add_onboard(elevators[0], 3)
    add_waiting(elevators[0], 4)

    add_onboard(elevators[1], 2)
    add_waiting(elevators[1], 1)

    add_onboard(elevators[2], 1)
    add_waiting(elevators[2], 5)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_select_empty_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that an elevator with no assigned passengers
    is preferred over elevators with passengers.
    """

    add_onboard(elevators[0], 3)
    add_waiting(elevators[0], 2)

    add_onboard(elevators[1], 1)
    add_waiting(elevators[1], 2)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_all_empty_elevators_select_first(
    scheduler,
    elevators,
    passenger
):
    """
    When every elevator has zero cost,
    the first eligible elevator is selected.
    """

    assert scheduler.select_elevator(
        passenger
    ) is elevators[0]


def test_tie_uses_eligible_order(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that ties are resolved using
    System.eligible_elevators() order.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


@pytest.mark.parametrize(
    "normalize,expected_id",
    [
        (True, 1),
        (False, 0),
    ]
)
def test_normalization_changes_elevator_selection(
    mock_system,
    elevators,
    passenger,
    normalize,
    expected_id
):
    """
    Verify that normalization can change which
    elevator is selected.

    Elevator 0:
        Capacity = 4
        Onboard = 1
        Waiting = 1
        Total = 2
        Normalized cost = 0.5

    Elevator 1:
        Capacity = 10
        Onboard = 2
        Waiting = 1
        Total = 3
        Normalized cost = 0.3

    Elevator 2:
        Capacity = 8
        Onboard = 3
        Waiting = 2
        Total = 5
        Normalized cost = 0.625

    Absolute mode selects Elevator 0.
    Normalized mode selects Elevator 1.
    """

    elevators[0].capacity = 4
    elevators[1].capacity = 10
    elevators[2].capacity = 8

    add_onboard(elevators[0], 1)
    add_waiting(elevators[0], 1)

    add_onboard(elevators[1], 2)
    add_waiting(elevators[1], 1)

    add_onboard(elevators[2], 3)
    add_waiting(elevators[2], 2)

    scheduler = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler.set_system(mock_system)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[expected_id]


def test_only_eligible_elevators_considered(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that an ineligible elevator cannot
    be selected even when it has lower cost.
    """

    add_onboard(elevators[1], 4)
    add_waiting(elevators[1], 3)

    add_onboard(elevators[2], 1)
    add_waiting(elevators[2], 2)

    # Elevator 0 is empty but ineligible.
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the inherited selection algorithm
    raises ValueError when no elevators are eligible.
    """

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


# ========================================================
# Dynamic passenger changes
# ========================================================

def test_cost_after_passenger_pickup(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Moving a passenger from waiting to onboard
    must preserve total assigned passenger count.

    This is an important invariant of the total-count
    scheduler.
    """

    elevator = elevators[0]

    add_waiting(elevator, 3)

    before = scheduler.cost(
        elevator,
        passenger
    )

    # Move one passenger from waiting to onboard.
    moved_passenger = elevator.waiting_up.pop_next(5)

    elevator.travelling_up.add(
        10,
        moved_passenger
    )

    after = scheduler.cost(
        elevator,
        passenger
    )

    assert after == pytest.approx(before)


def test_cost_after_passenger_dropoff(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Removing an onboard passenger must reduce
    total assigned passenger count.
    """

    elevator = elevators[0]

    add_onboard(elevator, 3)
    add_waiting(elevator, 2)

    before = scheduler.cost(
        elevator,
        passenger
    )

    elevator.travelling_up.pop_next(10)

    after = scheduler.cost(
        elevator,
        passenger
    )

    expected_difference = (
        1 / elevator.capacity
        if normalize
        else 1
    )

    assert before - after == pytest.approx(
        expected_difference
    )


def test_cost_after_new_passenger_added(
    scheduler,
    elevators,
    passenger,
    normalize
):
    """
    Adding a waiting passenger increases
    total assigned passenger count.
    """

    elevator = elevators[0]

    add_onboard(elevator, 2)
    add_waiting(elevator, 2)

    before = scheduler.cost(
        elevator,
        passenger
    )

    add_waiting(elevator, 1)

    after = scheduler.cost(
        elevator,
        passenger
    )

    expected_difference = (
        1 / elevator.capacity
        if normalize
        else 1
    )

    assert after - before == pytest.approx(
        expected_difference
    )


# ========================================================
# State preservation
# ========================================================

def test_selection_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that scheduler selection does not
    register passengers with elevators.

    Registration remains System's responsibility.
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
    Verify that selection does not modify
    elevator position or direction.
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


def test_cost_does_not_modify_passenger_collections(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost evaluation does not
    modify waiting or onboard passenger queues.
    """

    elevator = elevators[0]

    add_onboard(elevator, 3)
    add_waiting(elevator, 4)

    onboard_before = elevator.travelling_up.count()
    waiting_before = elevator.waiting_up.count()

    scheduler.cost(
        elevator,
        passenger
    )

    assert elevator.travelling_up.count() == onboard_before
    assert elevator.waiting_up.count() == waiting_before


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Repeated selection must produce the same result
    when elevator state and eligibility are unchanged.
    """

    add_onboard(elevators[0], 3)
    add_waiting(elevators[0], 4)

    add_onboard(elevators[1], 1)
    add_waiting(elevators[1], 1)

    add_onboard(elevators[2], 2)
    add_waiting(elevators[2], 3)

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[1]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger,
    normalize
):
    """
    Verify that two independently constructed
    schedulers produce identical selections when
    attached to the same System.
    """

    scheduler1 = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler2 = PassengerCountTotalScheduler(
        normalize=normalize
    )

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    add_onboard(elevators[0], 3)
    add_waiting(elevators[0], 4)

    add_onboard(elevators[1], 1)
    add_waiting(elevators[1], 1)

    add_onboard(elevators[2], 2)
    add_waiting(elevators[2], 3)

    assert scheduler1.select_elevator(
        passenger
    ) is elevators[1]

    assert scheduler2.select_elevator(
        passenger
    ) is elevators[1]

    assert scheduler1 is not scheduler2
    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system


# ========================================================
# Reset behavior
# ========================================================

def test_reset_preserves_configuration(
    scheduler,
    mock_system,
    normalize
):
    """
    Verify that reset preserves:
      - System reference.
      - Normalization configuration.
    """

    scheduler.reset()

    assert scheduler.system is mock_system
    assert scheduler.normalize is normalize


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
