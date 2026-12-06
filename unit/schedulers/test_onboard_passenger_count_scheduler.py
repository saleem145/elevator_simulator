from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.onboard_passenger_count_scheduler import (
    OnboardPassengerCountScheduler
)


# ========================================================
# Helper functions
# ========================================================

def make_passenger(passenger_id):
    """
    Create a mocked passenger.

    The scheduler only counts onboard passengers,
    so passenger lifecycle details are unnecessary.

    Args:
        passenger_id:
            Unique passenger identifier.

    Returns:
        Mock passenger object.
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

    Args:
        elevator:
            Elevator receiving passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        destination:
            Destination floor used as the collection key.

    The real PassengerCollection class groups onboard
    passengers by their destination floors.

    Returns:
        List of added passengers.
    """
    passengers = []

    for i in range(count):

        passenger = make_passenger(f"P{i}")

        if direction == "up":
            elevator.travelling_up.add(
                destination,
                passenger
            )

        elif direction == "down":
            elevator.travelling_down.add(
                destination,
                passenger
            )

        else:
            raise ValueError("Invalid test direction")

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

    Waiting passengers must not contribute to the
    onboard passenger count.

    Args:
        elevator:
            Elevator receiving waiting passengers.

        count:
            Number of passengers to add.

        direction:
            "up" or "down".

        floor:
            Passenger pickup floor.
    """
    for i in range(count):

        passenger = make_passenger(f"W{i}")

        if direction == "up":
            elevator.waiting_up.add(floor, passenger)

        elif direction == "down":
            elevator.waiting_down.add(floor, passenger)

        else:
            raise ValueError("Invalid test direction")


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    Each elevator contains four independent
    PassengerCollection instances:

      - travelling_up
      - travelling_down
      - waiting_up
      - waiting_down

    The travelling_passenger_count() method is
    implemented using the real collections.

    This allows tests to verify that the scheduler
    counts onboard passengers in both directions.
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
    Create a mocked System with three elevators.

    All elevators are eligible by default.

    Individual tests can override eligibility
    to simulate zoned and express elevators.
    """
    system = Mock()

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct a fresh OnboardPassengerCountScheduler.

    Initialization is inherited from BaseScheduler.
    """
    return OnboardPassengerCountScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a new incoming passenger request.

    The scheduler does not inspect this passenger's
    attributes when calculating onboard count.
    """
    return Mock(id="NEW")


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Inherits from CostBasedScheduler.
      - Inherits from BaseScheduler.
      - Retains the original System reference.
    """
    assert isinstance(
        scheduler,
        OnboardPassengerCountScheduler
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
    Verify that cost() is implemented directly
    by OnboardPassengerCountScheduler.
    """
    assert (
        scheduler.cost.__func__
        is OnboardPassengerCountScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


# ========================================================
# Empty elevator
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that an elevator carrying no passengers
    has a cost of zero.
    """
    assert scheduler.cost(
        elevators[0],
        passenger
    ) == 0


def test_all_empty_elevators_select_first(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that when all elevators are empty,
    the first eligible elevator is selected.
    """
    assert scheduler.select_elevator(
        passenger
    ) is elevators[0]


# ========================================================
# Onboard passenger counting
# ========================================================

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
    Verify that cost equals the number of
    passengers currently onboard.

    The scheduler does not enforce capacity.
    It simply reports the count returned
    by Elevator.travelling_passenger_count().
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        count,
        direction="up"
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
    Verify that upward-travelling passengers
    contribute to the onboard count.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        3,
        direction="up"
    )

    assert scheduler.cost(elevator, passenger) == 3


def test_counts_downward_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that downward-travelling passengers
    contribute to the onboard count.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        4,
        direction="down"
    )

    assert scheduler.cost(elevator, passenger) == 4


def test_counts_both_directions(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the total onboard count includes
    passengers travelling in both directions.

    Upward: 3
    Downward: 2

    Expected cost: 5
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        3,
        direction="up"
    )

    add_onboard_passengers(
        elevator,
        2,
        direction="down"
    )

    assert scheduler.cost(elevator, passenger) == 5


def test_multiple_destination_floors(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passengers travelling to different
    destination floors are all counted.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        2,
        direction="up",
        destination=5
    )

    add_onboard_passengers(
        elevator,
        3,
        direction="up",
        destination=10
    )

    add_onboard_passengers(
        elevator,
        1,
        direction="down",
        destination=2
    )

    assert scheduler.cost(elevator, passenger) == 6


# ========================================================
# Waiting passengers are excluded
# ========================================================

def test_waiting_passengers_not_counted(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passengers waiting for pickup
    do not contribute to the onboard count.
    """
    elevator = elevators[0]

    add_waiting_passengers(
        elevator,
        5,
        direction="up"
    )

    add_waiting_passengers(
        elevator,
        3,
        direction="down"
    )

    assert scheduler.cost(elevator, passenger) == 0


def test_waiting_and_onboard_passengers(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that only onboard passengers contribute
    when both waiting and onboard passengers exist.

    Onboard: 4
    Waiting: 7

    Expected cost: 4
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        4,
        direction="up"
    )

    add_waiting_passengers(
        elevator,
        7,
        direction="down"
    )

    assert scheduler.cost(elevator, passenger) == 4


def test_new_passenger_not_counted(
    scheduler,
    elevators
):
    """
    Verify that the incoming passenger does not
    affect the onboard count before boarding.
    """
    elevator = elevators[0]

    add_onboard_passengers(elevator, 2)

    new_passenger1 = Mock(id="NEW1")
    new_passenger2 = Mock(id="NEW2")

    assert scheduler.cost(elevator, new_passenger1) == 2
    assert scheduler.cost(elevator, new_passenger2) == 2


# ========================================================
# Capacity independence
# ========================================================

def test_cost_independent_of_capacity(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler does not normalize
    passenger count by elevator capacity.

    Capacity is not part of this cost function.
    """
    elevator = elevators[0]

    elevator.capacity = 100

    add_onboard_passengers(elevator, 3)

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
    Verify that cost() delegates directly to
    Elevator.travelling_passenger_count().

    The count method must be called exactly once
    without arguments.
    """
    elevator = elevators[0]

    elevator.travelling_passenger_count.reset_mock()
    elevator.travelling_passenger_count.side_effect = None
    elevator.travelling_passenger_count.return_value = 7

    result = scheduler.cost(elevator, passenger)

    assert result == 7

    elevator.travelling_passenger_count.assert_called_once_with()


def test_cost_does_not_inspect_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() does not inspect the
    incoming passenger's attributes.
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
    Verify that the elevator with the fewest
    onboard passengers is selected.

    Elevator 0: 5 passengers
    Elevator 1: 2 passengers
    Elevator 2: 4 passengers

    Expected: Elevator 1
    """
    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 2)
    add_onboard_passengers(elevators[2], 4)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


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

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that equal onboard counts are resolved
    using eligible elevator order.
    """
    for elevator in elevators:
        add_onboard_passengers(elevator, 3)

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
    add_onboard_passengers(elevators[1], 5)
    add_onboard_passengers(elevators[2], 2)

    # Elevator 0 is empty but ineligible.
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
    Verify that selection raises ValueError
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
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler does not register
    passengers with elevators.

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
    change elevator position or direction.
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
    passengers from onboard or waiting collections.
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
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that repeated selections produce
    the same result when elevator state is unchanged.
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
    Verify that two scheduler instances produce
    identical selections given the same System state.
    """
    scheduler1 = OnboardPassengerCountScheduler(mock_system)
    scheduler2 = OnboardPassengerCountScheduler(mock_system)

    add_onboard_passengers(elevators[0], 5)
    add_onboard_passengers(elevators[1], 1)
    add_onboard_passengers(elevators[2], 3)

    assert scheduler1.select_elevator(passenger) is elevators[1]
    assert scheduler2.select_elevator(passenger) is elevators[1]


# ========================================================
# Reset behavior
# ========================================================

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    Verify that the scheduler inherits the default
    reset() implementation from BaseScheduler.

    The scheduler maintains no assignment history.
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
    change scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


# ========================================================
# Additional edge cases
# ========================================================

def test_cost_after_passenger_dropoff(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that removing an onboard passenger
    reduces the cost immediately.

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
    Verify that adding a new onboard passenger
    immediately increases the cost.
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
    Verify that onboard count depends on passenger
    count rather than destination-floor ordering.
    """
    elevator = elevators[0]

    add_onboard_passengers(
        elevator,
        2,
        direction="up",
        destination=18
    )

    add_onboard_passengers(
        elevator,
        1,
        direction="up",
        destination=5
    )

    add_onboard_passengers(
        elevator,
        3,
        direction="down",
        destination=2
    )

    assert scheduler.cost(elevator, passenger) == 6
