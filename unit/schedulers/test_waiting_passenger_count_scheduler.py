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

        # Bind the elevator using a default argument
        # to avoid Python's late-binding closure behavior.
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

    Individual tests can override eligible_elevators()
    to simulate zoned or express elevator configurations.
    """

    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh WaitingPassengerCountScheduler.

    The scheduler is constructed without System.

    System is subsequently attached using set_system().

    Each test receives an independent scheduler instance.
    """

    scheduler = WaitingPassengerCountScheduler()

    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.

    The scheduler does not inspect passenger attributes
    when calculating the waiting passenger count.
    """

    return Mock(id="NEW")


# ========================================================
# Test helpers
# ========================================================

def add_waiting(elevator, count, direction="up", floor=5):
    """
    Add count passengers to the specified waiting queue.

    Args:
        elevator:
            Elevator receiving the passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        floor:
            Passenger pickup floor.

    Returns:
        List of passengers added to the collection.

    Passengers are grouped by pickup floor.
    """

    if direction == "up":
        collection = elevator.waiting_up

    elif direction == "down":
        collection = elevator.waiting_down

    else:
        raise ValueError(
            "Invalid passenger direction"
        )

    passengers = []

    for i in range(count):

        passenger = Mock(id=f"W{i}")

        collection.add(
            floor,
            passenger
        )

        passengers.append(passenger)

    return passengers


def add_onboard(elevator, count, direction="up", floor=10):
    """
    Add passengers to an onboard collection.

    Onboard passengers must not affect waiting-count cost.

    Args:
        elevator:
            Elevator receiving onboard passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        floor:
            Passenger destination floor.
    """

    if direction == "up":
        collection = elevator.travelling_up

    elif direction == "down":
        collection = elevator.travelling_down

    else:
        raise ValueError(
            "Invalid passenger direction"
        )

    for i in range(count):

        collection.add(
            floor,
            Mock(id=f"O{i}")
        )


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Inherits from CostBasedScheduler.
      - Inherits from BaseScheduler.
      - Retains the attached System reference.
    """

    assert isinstance(
        scheduler,
        WaitingPassengerCountScheduler
    )

    assert isinstance(
        scheduler,
        CostBasedScheduler
    )

    assert isinstance(
        scheduler,
        BaseScheduler
    )

    assert scheduler.system is mock_system


def test_inherits_select_elevator(scheduler):
    """
    Verify that select_elevator() is inherited from
    CostBasedScheduler rather than duplicated.

    All cost-based schedulers share the same
    minimum-cost selection implementation.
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
# Deferred System attachment
# ========================================================

def test_constructor_starts_without_system():
    """
    Verify that the scheduler can be constructed
    independently of System.

    The constructor must not require arguments.
    """

    scheduler = WaitingPassengerCountScheduler()

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system):
    """
    Verify that set_system() stores the exact
    System instance supplied by the caller.

    The scheduler must retain the original object
    rather than constructing or copying System.
    """

    scheduler = WaitingPassengerCountScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    Verify that None cannot be attached as System.

    A failed attachment must leave the scheduler
    unattached.
    """

    scheduler = WaitingPassengerCountScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    Verify that a scheduler already attached to one
    System cannot be attached to another System.

    The original System reference must be preserved.
    """

    scheduler = WaitingPassengerCountScheduler()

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
    Verify that repeatedly attaching the same System
    does not modify scheduler state.

    This is important for schedulers that maintain
    configuration or assignment history.
    """

    scheduler = WaitingPassengerCountScheduler()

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
    Verify that a scheduler constructed without System
    can select elevators after attachment.

    Elevator 0: 5 waiting passengers.
    Elevator 1: 1 waiting passenger.
    Elevator 2: 3 waiting passengers.

    Expected selection: Elevator 1.
    """

    scheduler = WaitingPassengerCountScheduler()

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 1)
    add_waiting(elevators[2], 3)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


# ========================================================
# Cost calculation
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler,
    elevators,
    passenger
):
    """
    An elevator with no waiting passengers
    must have cost zero.
    """

    assert scheduler.cost(
        elevators[0],
        passenger
    ) == 0


@pytest.mark.parametrize(
    "count",
    [0, 1, 2, 3, 4, 8, 12]
)
def test_cost_equals_waiting_count(
    scheduler,
    elevators,
    passenger,
    count
):
    """
    Verify that cost equals the total waiting
    passenger count.

    The scheduler does not enforce elevator capacity.
    """

    elevator = elevators[0]

    add_waiting(
        elevator,
        count
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == count


def test_counts_upward_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Upward waiting passengers contribute to cost.
    """

    elevator = elevators[0]

    add_waiting(
        elevator,
        3,
        "up"
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == 3


def test_counts_downward_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Downward waiting passengers contribute to cost.
    """

    elevator = elevators[0]

    add_waiting(
        elevator,
        4,
        "down"
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == 4


def test_counts_both_directions(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that waiting passengers in both directions
    contribute to the cost.

    Upward: 3
    Downward: 2

    Expected cost: 5
    """

    elevator = elevators[0]

    add_waiting(
        elevator,
        3,
        "up"
    )

    add_waiting(
        elevator,
        2,
        "down"
    )

    assert scheduler.cost(
        elevator,
        passenger
    ) == 5


def test_multiple_pickup_floors(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passengers waiting at different
    pickup floors are all counted.
    """

    elevator = elevators[0]

    add_waiting(elevator, 2, "up", 5)
    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 1, "down", 15)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 6


def test_multiple_passengers_same_floor(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that multiple passengers waiting at the
    same floor are counted independently.

    The cost represents the number of passengers,
    not the number of distinct pickup floors.
    """

    elevator = elevators[0]

    add_waiting(
        elevator,
        5,
        "up",
        7
    )

    assert elevator.waiting_up.count(7) == 5

    assert scheduler.cost(
        elevator,
        passenger
    ) == 5


def test_same_floor_both_directions(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passengers at the same floor
    travelling in opposite directions are counted.
    """

    elevator = elevators[0]

    add_waiting(elevator, 3, "up", 10)
    add_waiting(elevator, 2, "down", 10)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 5


# ========================================================
# Exclusion of onboard passengers
# ========================================================

def test_onboard_passengers_not_counted(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that onboard passengers do not
    contribute to the waiting passenger count.
    """

    elevator = elevators[0]

    add_onboard(elevator, 5, "up")
    add_onboard(elevator, 3, "down")

    assert scheduler.cost(
        elevator,
        passenger
    ) == 0


def test_waiting_and_onboard_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that only waiting passengers contribute
    when both waiting and onboard passengers exist.

    Waiting passengers: 4
    Onboard passengers: 7

    Expected cost: 4
    """

    elevator = elevators[0]

    add_waiting(elevator, 4, "up")
    add_onboard(elevator, 7, "down")

    assert scheduler.cost(
        elevator,
        passenger
    ) == 4


def test_new_passenger_not_counted(
    scheduler,
    elevators
):
    """
    Verify that the incoming passenger does not affect
    the waiting count until System registers them.

    The new passenger is passed to cost() but is
    not yet present in any waiting collection.
    """

    elevator = elevators[0]

    add_waiting(elevator, 2)

    new_passenger1 = Mock(id="NEW1")
    new_passenger2 = Mock(id="NEW2")

    assert scheduler.cost(
        elevator,
        new_passenger1
    ) == 2

    assert scheduler.cost(
        elevator,
        new_passenger2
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
    Verify that cost is not normalized by
    elevator capacity.

    The scheduler counts waiting passengers
    regardless of how many can board simultaneously.
    """

    elevator = elevators[0]

    add_waiting(elevator, 3)

    elevator.capacity = 100

    assert scheduler.cost(
        elevator,
        passenger
    ) == 3

    elevator.capacity = 4

    assert scheduler.cost(
        elevator,
        passenger
    ) == 3


# ========================================================
# Cost delegation
# ========================================================

def test_cost_calls_waiting_passenger_count(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() delegates directly to
    Elevator.waiting_passenger_count().

    The count method must be called exactly once
    without arguments.
    """

    elevator = elevators[0]

    elevator.waiting_passenger_count.side_effect = None
    elevator.waiting_passenger_count.return_value = 7
    elevator.waiting_passenger_count.reset_mock()

    result = scheduler.cost(
        elevator,
        passenger
    )

    assert result == 7

    elevator.waiting_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() does not inspect the
    incoming passenger's attributes.
    """

    scheduler.cost(
        elevators[0],
        passenger
    )

    assert passenger.mock_calls == []


# ========================================================
# Elevator selection
# ========================================================

def test_select_fewest_waiting_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the elevator with the fewest
    waiting passengers is selected.

    Elevator 0: 5
    Elevator 1: 2
    Elevator 2: 4

    Expected: Elevator 1
    """

    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 2)
    add_waiting(elevators[2], 4)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_select_empty_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that an elevator with no waiting passengers
    is preferred over elevators with pending pickups.
    """

    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 3)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_all_empty_elevators_select_first(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the first eligible elevator is
    selected when all costs are zero.
    """

    assert scheduler.select_elevator(
        passenger
    ) is elevators[0]


def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that equal waiting counts are resolved
    using eligible elevator order.
    """

    for elevator in elevators:
        add_waiting(elevator, 3)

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
    Verify that tie-breaking follows the order
    returned by System.eligible_elevators().
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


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
    Verify that an ineligible elevator cannot
    be selected even when it has the lowest cost.
    """

    add_waiting(elevators[1], 5)
    add_waiting(elevators[2], 2)

    # Elevator 0 has zero cost but is ineligible.
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_eligibility_checked_for_each_request(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligibility is retrieved separately
    for every incoming passenger request.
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
    Verify that the inherited CostBasedScheduler
    implementation raises ValueError when no
    elevators are eligible.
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
    Verify that scheduler selection does not register
    the incoming passenger with any elevator.

    Passenger registration remains System's responsibility.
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
    Verify that selecting an elevator does not
    modify elevator position or direction.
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
    Verify that evaluating cost does not remove
    passengers from waiting or onboard collections.
    """

    elevator = elevators[0]

    add_waiting(elevator, 3)
    add_onboard(elevator, 2)

    waiting_before = elevator.waiting_up.count()
    onboard_before = elevator.travelling_up.count()

    scheduler.cost(
        elevator,
        passenger
    )

    assert elevator.waiting_up.count() == waiting_before
    assert elevator.travelling_up.count() == onboard_before


# ========================================================
# Dynamic queue changes
# ========================================================

def test_cost_after_passenger_pickup(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that removing a waiting passenger
    immediately reduces the cost.

    The scheduler must not cache previous counts.
    """

    elevator = elevators[0]

    add_waiting(elevator, 3)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 3

    elevator.waiting_up.pop_next(5)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 2


def test_cost_after_new_passenger_added(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that adding a waiting passenger
    immediately increases the cost.
    """

    elevator = elevators[0]

    add_waiting(elevator, 2)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 2

    add_waiting(elevator, 1)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 3


def test_waiting_count_independent_of_floor_order(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that waiting count depends on the
    number of passengers rather than pickup-floor order.
    """

    elevator = elevators[0]

    add_waiting(elevator, 2, "up", 18)
    add_waiting(elevator, 1, "up", 5)
    add_waiting(elevator, 3, "down", 10)

    assert scheduler.cost(
        elevator,
        passenger
    ) == 6


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that repeated selections produce the same
    result when elevator state and eligibility are unchanged.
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
    mock_system,
    elevators,
    passenger
):
    """
    Verify that two independently constructed schedulers
    produce identical selections when attached to
    the same System.

    Each scheduler maintains its own instance state
    while sharing the same elevator collection.
    """

    scheduler1 = WaitingPassengerCountScheduler()
    scheduler2 = WaitingPassengerCountScheduler()

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    add_waiting(elevators[0], 5)
    add_waiting(elevators[1], 1)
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

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    Verify that the stateless scheduler inherits
    the default BaseScheduler.reset() implementation.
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
    Verify that repeated reset calls do not
    modify scheduler configuration or state.
    """

    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state
