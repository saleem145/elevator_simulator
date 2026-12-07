from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.passenger_count_onboard_scheduler import (
    PassengerCountOnboardScheduler,
)


# ========================================================
# Helper functions
# ========================================================

def make_passenger(passenger_id):
    """
    Create a mocked passenger.

    The scheduler only counts onboard passengers,
    so passenger lifecycle attributes are unnecessary.
    """
    return Mock(id=passenger_id)


def add_onboard_passengers(
    elevator,
    count,
    direction="up",
    destination=10
):
    """
    Add passengers to an elevator's onboard collection.

    Onboard passengers are indexed by destination floor.

    Args:
        elevator:
            Elevator receiving passengers.
        count:
            Number of passengers to add.
        direction:
            "up" or "down".
        destination:
            Destination floor.

    Returns:
        List of passengers added.
    """
    if direction == "up":
        collection = elevator.travelling_up
    elif direction == "down":
        collection = elevator.travelling_down
    else:
        raise ValueError("Invalid test direction")

    passengers = []

    for i in range(count):
        passenger = make_passenger(f"P{i}")
        collection.add(destination, passenger)
        passengers.append(passenger)

    return passengers


def add_waiting_passengers(
    elevator,
    count,
    direction="up",
    floor=5
):
    """
    Add passengers to an elevator's waiting collection.

    Waiting passengers must not contribute to
    onboard passenger count.
    """
    if direction == "up":
        collection = elevator.waiting_up
    elif direction == "down":
        collection = elevator.waiting_down
    else:
        raise ValueError("Invalid test direction")

    for i in range(count):
        collection.add(
            floor,
            make_passenger(f"W{i}")
        )


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with real
    PassengerCollection instances.

    Each elevator maintains:
      - travelling_up
      - travelling_down
      - waiting_up
      - waiting_down

    travelling_passenger_count() is backed by the
    actual collections rather than a fixed mock value.
    """
    result = []

    for i in range(3):
        elevator = Mock()
        elevator.id = i
        elevator.capacity = 8

        elevator.travelling_up = PassengerCollection()
        elevator.travelling_down = PassengerCollection()
        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()

        def count_onboard(e=elevator):
            return (
                e.travelling_up.count()
                + e.travelling_down.count()
            )

        elevator.travelling_passenger_count.side_effect = (
            count_onboard
        )

        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System containing three elevators.

    All elevators are eligible by default.
    """
    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct and attach a fresh scheduler.

    The constructor takes no System argument.
    System is attached using set_system().
    """
    # Preserve original absolute-count expectations in legacy tests.
    # Normalized behavior is tested separately below.
    scheduler = PassengerCountOnboardScheduler(normalize=False)
    scheduler.set_system(mock_system)
    return scheduler


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.
    """
    return Mock(id="NEW")


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify scheduler inheritance and System attachment.
    """
    assert isinstance(
        scheduler,
        PassengerCountOnboardScheduler
    )
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that select_elevator() is inherited
    from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_cost_implemented_by_concrete_scheduler(scheduler):
    """
    Verify that cost() is implemented by
    PassengerCountOnboardScheduler.
    """
    assert (
        scheduler.cost.__func__
        is PassengerCountOnboardScheduler.cost
    )


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_without_system():
    """
    Verify that the scheduler can be constructed
    independently of System.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system):
    """
    Verify that set_system() stores the exact
    System object supplied.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    Verify that None is not a valid System reference.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    Verify that an attached scheduler cannot be
    attached to a different System instance.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)
    scheduler.set_system(mock_system)

    another_system = Mock()

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(another_system)

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system):
    """
    Reattaching the same System must not modify
    scheduler state.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state
    assert scheduler.system is mock_system


def test_selection_after_deferred_attachment(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that selection works after System attachment.

    Elevator 0: 5 onboard
    Elevator 1: 1 onboard
    Elevator 2: 3 onboard

    Expected: Elevator 1.
    """
    scheduler = PassengerCountOnboardScheduler(normalize=False)

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 1)
    add_onboard_passengers(elevators[2], 3)

    assert scheduler.select_elevator(passenger) is elevators[1]


# ========================================================
# Cost calculation
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler,
    elevators,
    passenger
):
    """
    An elevator carrying no passengers has zero cost.
    """
    assert scheduler.cost(elevators[0], passenger) == 0


@pytest.mark.parametrize(
    "count",
    [0, 1, 2, 3, 4, 8, 12]
)
def test_cost_equals_onboard_count(
    scheduler,
    elevators,
    passenger,
    count
):
    """
    Verify that cost equals the number of onboard
    passengers, independent of elevator capacity.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, count)

    assert scheduler.cost(elevator, passenger) == count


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
    up_count,
    down_count
):
    """
    Verify that upward and downward onboard
    passengers are both counted.

    Expected cost is up_count + down_count.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        up_count,
        direction="up"
    )

    add_onboard_passengers(
        elevator,
        down_count,
        direction="down"
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == up_count + down_count


def test_multiple_destination_floors(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passengers travelling to different
    destinations are all counted.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator, 2, "up", destination=5
    )
    add_onboard_passengers(
        elevator, 3, "up", destination=10
    )
    add_onboard_passengers(
        elevator, 1, "down", destination=2
    )

    assert scheduler.cost(elevator, passenger) == 6


def test_multiple_passengers_same_destination(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passenger count, rather than distinct
    destination count, determines cost.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator, 5, "up", destination=10
    )

    assert elevator.travelling_up.count(10) == 5
    assert scheduler.cost(elevator, passenger) == 5


# ========================================================
# Waiting passengers are excluded
# ========================================================

def test_waiting_passengers_not_counted(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that waiting passengers do not contribute
    to onboard passenger count.
    """
    elevator = elevators[0]

    add_waiting_passengers(elevator, 5, "up")
    add_waiting_passengers(elevator, 3, "down")

    assert scheduler.cost(elevator, passenger) == 0


def test_waiting_and_onboard_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that only onboard passengers contribute.

    Onboard: 4
    Waiting: 7
    Expected cost: 4.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 4, "up")
    add_waiting_passengers(elevator, 7, "down")

    assert scheduler.cost(elevator, passenger) == 4


def test_new_passenger_not_counted(scheduler, elevators):
    """
    Verify that the incoming passenger does not
    affect onboard count before boarding.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 2)

    assert scheduler.cost(
        elevator, Mock(id="NEW1")
    ) == 2

    assert scheduler.cost(
        elevator, Mock(id="NEW2")
    ) == 2


# ========================================================
# Capacity independence
# ========================================================

def test_cost_independent_of_capacity(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that changing elevator capacity does
    not change onboard passenger count cost.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 3)

    elevator.capacity = 100
    assert scheduler.cost(elevator, passenger) == 3

    elevator.capacity = 4
    assert scheduler.cost(elevator, passenger) == 3


# ========================================================
# Cost function delegation
# ========================================================

def test_cost_calls_travelling_passenger_count(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() calls
    travelling_passenger_count() exactly once.
    """
    elevator = elevators[0]

    elevator.travelling_passenger_count.side_effect = None
    elevator.travelling_passenger_count.return_value = 7
    elevator.travelling_passenger_count.reset_mock()

    result = scheduler.cost(elevator, passenger)

    assert result == 7

    elevator.travelling_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() does not inspect attributes
    of the incoming passenger.
    """
    scheduler.cost(elevators[0], passenger)

    assert passenger.mock_calls == []


# ========================================================
# Elevator selection
# ========================================================

def test_select_fewest_onboard_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Select the elevator with the fewest onboard passengers.

    Elevator 0: 5
    Elevator 1: 2
    Elevator 2: 4

    Expected: Elevator 1.
    """
    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 2)
    add_onboard_passengers(elevators[2], 4)

    assert scheduler.select_elevator(passenger) is elevators[1]


def test_select_empty_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that an empty elevator is preferred
    over elevators carrying passengers.
    """
    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 3)

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_all_empty_elevators_select_first(
    scheduler,
    elevators,
    passenger
):
    """
    When all elevators have zero cost,
    select the first eligible elevator.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]


def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger
):
    """
    Equal onboard counts are resolved using
    eligible elevator order.
    """
    for elevator in elevators:
        add_onboard_passengers(elevator, 3)

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_tie_uses_eligible_order(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that tie-breaking respects the order
    returned by System.eligible_elevators().
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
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
    Verify that an ineligible elevator cannot be
    selected even when it has a lower cost.
    """
    add_onboard_passengers(elevators[1], 5)
    add_onboard_passengers(elevators[2], 2)

    # Elevator 0 has cost zero but is ineligible.
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_eligibility_checked_for_each_request(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligibility is checked separately
    for each incoming passenger.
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
# State preservation
# ========================================================

def test_selection_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that selection does not register passengers.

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
    Verify that cost evaluation does not remove
    onboard or waiting passengers.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 3)
    add_waiting_passengers(elevator, 2)

    original_onboard = elevator.travelling_up.count()
    original_waiting = elevator.waiting_up.count()

    scheduler.cost(elevator, passenger)

    assert elevator.travelling_up.count() == original_onboard
    assert elevator.waiting_up.count() == original_waiting


# ========================================================
# Dynamic onboard changes
# ========================================================

def test_cost_after_passenger_dropoff(
    scheduler,
    elevators,
    passenger
):
    """
    Removing an onboard passenger reduces cost immediately.

    The scheduler must not cache previous counts.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 3)

    assert scheduler.cost(elevator, passenger) == 3

    elevator.travelling_up.pop_next(10)

    assert scheduler.cost(elevator, passenger) == 2


def test_cost_after_new_passenger_boards(
    scheduler,
    elevators,
    passenger
):
    """
    Adding an onboard passenger increases cost immediately.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 2)

    assert scheduler.cost(elevator, passenger) == 2

    add_onboard_passengers(elevator, 1)

    assert scheduler.cost(elevator, passenger) == 3


def test_onboard_count_independent_of_destination_order(
    scheduler,
    elevators,
    passenger
):
    """
    Cost depends on passenger count, not destination order.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator, 2, "up", destination=18
    )
    add_onboard_passengers(
        elevator, 1, "up", destination=5
    )
    add_onboard_passengers(
        elevator, 3, "down", destination=2
    )

    assert scheduler.cost(elevator, passenger) == 6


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
    when elevator state and eligibility are unchanged.
    """
    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 1)
    add_onboard_passengers(elevators[2], 3)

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
    Verify that independently constructed schedulers
    produce identical results when attached to
    the same System.
    """
    scheduler1 = PassengerCountOnboardScheduler(normalize=False)
    scheduler2 = PassengerCountOnboardScheduler(normalize=False)

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 1)
    add_onboard_passengers(elevators[2], 3)

    assert scheduler1.select_elevator(passenger) is elevators[1]
    assert scheduler2.select_elevator(passenger) is elevators[1]

    assert scheduler1 is not scheduler2
    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system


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
    Reset must preserve the original System reference.
    """
    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets must not change scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


# ========================================================
# Normalization configuration and behavior
# ========================================================

def test_normalization_enabled_by_default():
    """Omitting normalize must enable capacity normalization."""
    scheduler = PassengerCountOnboardScheduler()
    assert scheduler.normalize is True


@pytest.mark.parametrize("normalize", [True, False])
def test_constructor_stores_normalize_flag(normalize):
    """Both explicitly configured modes are supported."""
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    assert scheduler.normalize is normalize
    assert scheduler.system is None


@pytest.mark.parametrize(
    "normalize,count,capacity,expected",
    [
        (True, 0, 8, 0.0),
        (True, 1, 8, 0.125),
        (True, 2, 8, 0.25),
        (True, 4, 8, 0.5),
        (True, 8, 8, 1.0),
        (True, 3, 4, 0.75),
        (False, 0, 8, 0),
        (False, 1, 8, 1),
        (False, 2, 8, 2),
        (False, 4, 8, 4),
        (False, 8, 8, 8),
        (False, 3, 4, 3),
    ]
)
def test_cost_with_and_without_normalization(
    elevators, passenger, normalize, count, capacity, expected
):
    """Compare normalized occupancy against absolute passenger count."""
    elevator = elevators[0]
    elevator.capacity = capacity
    add_onboard_passengers(elevator, count)
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


@pytest.mark.parametrize("normalize", [True, False])
def test_both_directions_in_both_modes(elevators, passenger, normalize):
    """Both onboard direction queues contribute in either mode."""
    elevator = elevators[0]
    elevator.capacity = 8
    add_onboard_passengers(elevator, 2, direction="up")
    add_onboard_passengers(elevator, 3, direction="down")
    add_waiting_passengers(elevator, 4, direction="up")
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    expected = 5 / 8 if normalize else 5
    assert scheduler.cost(elevator, passenger) == pytest.approx(expected)


@pytest.mark.parametrize("normalize", [True, False])
def test_cost_changes_after_dropoff_in_both_modes(
    elevators, passenger, normalize
):
    """The cost reflects dynamic occupancy changes in both modes."""
    elevator = elevators[0]
    elevator.capacity = 8
    add_onboard_passengers(elevator, 3)
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    divisor = 8 if normalize else 1
    assert scheduler.cost(elevator, passenger) == pytest.approx(3 / divisor)
    elevator.travelling_up.pop_next(10)
    assert scheduler.cost(elevator, passenger) == pytest.approx(2 / divisor)


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_normalized_cost_rejects_nonpositive_capacity(
    elevators, passenger, capacity
):
    """Normalization must reject zero or negative elevator capacity."""
    elevator = elevators[0]
    elevator.capacity = capacity
    add_onboard_passengers(elevator, 2)
    scheduler = PassengerCountOnboardScheduler(normalize=True)
    with pytest.raises(ValueError, match="Elevator capacity must be positive"):
        scheduler.cost(elevator, passenger)


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_unnormalized_cost_ignores_invalid_capacity(
    elevators, passenger, capacity
):
    """Absolute count mode does not divide by or validate capacity."""
    elevator = elevators[0]
    elevator.capacity = capacity
    add_onboard_passengers(elevator, 2)
    scheduler = PassengerCountOnboardScheduler(normalize=False)
    assert scheduler.cost(elevator, passenger) == 2


def test_normalized_cost_responds_to_capacity_changes(elevators, passenger):
    """Changing capacity changes normalized cost but not passenger count."""
    elevator = elevators[0]
    add_onboard_passengers(elevator, 3)
    scheduler = PassengerCountOnboardScheduler(normalize=True)
    elevator.capacity = 6
    assert scheduler.cost(elevator, passenger) == pytest.approx(0.5)
    elevator.capacity = 12
    assert scheduler.cost(elevator, passenger) == pytest.approx(0.25)


@pytest.mark.parametrize("normalize,expected_id", [(True, 1), (False, 0)])
def test_normalization_changes_elevator_selection(
    mock_system, elevators, passenger, normalize, expected_id
):
    """Larger-capacity elevators may win despite higher absolute counts."""
    elevators[0].capacity = 4
    elevators[1].capacity = 10
    elevators[2].capacity = 8
    add_onboard_passengers(elevators[0], 2)   # 2/4 = 0.5
    add_onboard_passengers(elevators[1], 3)   # 3/10 = 0.3
    add_onboard_passengers(elevators[2], 5)   # 5/8 = 0.625
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    scheduler.set_system(mock_system)
    assert scheduler.select_elevator(passenger) is elevators[expected_id]


@pytest.mark.parametrize("normalize", [True, False])
def test_reset_preserves_normalization_configuration(mock_system, normalize):
    """Reset does not change the normalization setting or System binding."""
    scheduler = PassengerCountOnboardScheduler(normalize=normalize)
    scheduler.set_system(mock_system)
    scheduler.reset()
    assert scheduler.normalize is normalize
    assert scheduler.system is mock_system
