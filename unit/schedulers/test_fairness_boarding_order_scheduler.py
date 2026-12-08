from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.fairness_boarding_order_scheduler import (
    FairnessBoardingOrderScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with real waiting
    passenger collections.

    Direction constants match the Elevator interface:

        UP = 1
        DOWN = -1
        IDLE = 0

    Waiting passenger counts are calculated dynamically
    from waiting_up and waiting_down.
    """
    result = []

    for elevator_id in range(3):
        elevator = Mock()

        elevator.id = elevator_id
        elevator.UP = 1
        elevator.DOWN = -1
        elevator.IDLE = 0

        elevator.current_floor = 5
        elevator.direction = elevator.UP

        elevator.waiting_up = PassengerCollection()
        elevator.waiting_down = PassengerCollection()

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
    system.current_time = 100

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct and attach a fresh fairness scheduler.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)
    return scheduler


@pytest.fixture
def passenger():
    """
    Create an incoming passenger at floor 8
    requesting upward transportation.
    """
    return make_passenger(
        passenger_id="NEW",
        source=8,
        direction=1
    )


# ========================================================
# Helper functions
# ========================================================

def make_passenger(passenger_id, source, direction):
    """
    Construct a passenger mock with the attributes
    inspected by FairnessBoardingOrderScheduler.
    """
    return Mock(
        id=passenger_id,
        source=source,
        direction=direction
    )


def add_waiting(
    elevator,
    floor,
    direction,
    count=1
):
    """
    Add passengers to an elevator's waiting collection.

    Args:
        elevator:
            Elevator receiving the passengers.

        floor:
            Pickup floor.

        direction:
            Elevator.UP or Elevator.DOWN.

        count:
            Number of passengers to add.
    """
    if direction == elevator.UP:
        collection = elevator.waiting_up
    elif direction == elevator.DOWN:
        collection = elevator.waiting_down
    else:
        raise ValueError("Invalid waiting direction")

    for i in range(count):
        collection.add(
            floor,
            make_passenger(
                passenger_id=f"P{floor}_{direction}_{i}",
                source=floor,
                direction=direction
            )
        )


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler inherits the expected
    interfaces and retains its System reference.
    """
    assert isinstance(
        scheduler,
        FairnessBoardingOrderScheduler
    )
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


def test_constructor_starts_without_system():
    """
    Scheduler construction must not require System.
    """
    scheduler = FairnessBoardingOrderScheduler()
    assert scheduler.system is None


def test_inherits_elevator_selection(scheduler):
    """
    Verify that select_elevator() is inherited
    from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_own_cost(scheduler):
    """
    Verify that cost() is implemented by the
    fairness scheduler.
    """
    assert (
        scheduler.cost.__func__
        is FairnessBoardingOrderScheduler.cost
    )


# ========================================================
# System attachment
# ========================================================

def test_set_system_attaches_reference(mock_system):
    """
    Verify that set_system() stores the original
    System reference.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    Verify that None cannot be attached as System.
    """
    scheduler = FairnessBoardingOrderScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    Verify that an attached scheduler cannot be
    attached to another System.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system):
    """
    Reattaching the same System must preserve state.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state


# ========================================================
# Initial direction selection
# ========================================================

@pytest.mark.parametrize(
    "direction",
    [1, -1]
)
def test_moving_elevator_preserves_direction(
    scheduler, elevators, direction
):
    """
    Moving elevators retain their current direction,
    regardless of the incoming passenger's location.
    """
    elevator = elevators[0]
    elevator.direction = direction

    new_passenger = make_passenger(
        "NEW", source=2, direction=1
    )

    assert scheduler.get_initial_direction(
        elevator, new_passenger
    ) == direction


def test_idle_elevator_moves_up_toward_passenger(
    scheduler, elevators
):
    """
    Idle elevator moves upward toward a passenger
    waiting above its current floor.
    """
    elevator = elevators[0]
    elevator.direction = elevator.IDLE

    new_passenger = make_passenger(
        "NEW", source=10, direction=-1
    )

    assert scheduler.get_initial_direction(
        elevator, new_passenger
    ) == elevator.UP


def test_idle_elevator_moves_down_toward_passenger(
    scheduler, elevators
):
    """
    Idle elevator moves downward toward a passenger
    waiting below its current floor.
    """
    elevator = elevators[0]
    elevator.direction = elevator.IDLE

    new_passenger = make_passenger(
        "NEW", source=2, direction=1
    )

    assert scheduler.get_initial_direction(
        elevator, new_passenger
    ) == elevator.DOWN


@pytest.mark.parametrize("direction", [1, -1])
def test_idle_elevator_uses_passenger_direction_at_same_floor(
    scheduler, elevators, direction
):
    """
    When the passenger is at the elevator's current
    floor, the passenger's direction determines the
    initial sweep.
    """
    elevator = elevators[0]
    elevator.direction = elevator.IDLE

    new_passenger = make_passenger(
        "NEW", source=5, direction=direction
    )

    assert scheduler.get_initial_direction(
        elevator, new_passenger
    ) == direction


# ========================================================
# Boarding key: Upward initial direction
# ========================================================

@pytest.mark.parametrize(
    "pickup_floor,requested_direction,expected",
    [
        (5, 1, (0, 5)),
        (8, 1, (0, 8)),
        (12, 1, (0, 12)),
        (12, -1, (1, -12)),
        (3, -1, (1, -3)),
        (2, 1, (2, 2)),
    ]
)
def test_boarding_key_upward_sweep(
    scheduler,
    elevators,
    pickup_floor,
    requested_direction,
    expected
):
    """
    Verify the three upward-initialized sweeps.

    Sweep 0: UP ahead, ascending floors.
    Sweep 1: DOWN, descending floors.
    Sweep 2: UP behind, ascending floors.
    """
    elevator = elevators[0]

    assert scheduler.boarding_key(
        elevator,
        pickup_floor,
        requested_direction,
        elevator.UP
    ) == expected


# ========================================================
# Boarding key: Downward initial direction
# ========================================================

@pytest.mark.parametrize(
    "pickup_floor,requested_direction,expected",
    [
        (5, -1, (0, -5)),
        (3, -1, (0, -3)),
        (1, -1, (0, -1)),
        (2, 1, (1, 2)),
        (10, 1, (1, 10)),
        (8, -1, (2, -8)),
    ]
)
def test_boarding_key_downward_sweep(
    scheduler,
    elevators,
    pickup_floor,
    requested_direction,
    expected
):
    """
    Verify the three downward-initialized sweeps.

    Sweep 0: DOWN ahead, descending floors.
    Sweep 1: UP, ascending floors.
    Sweep 2: DOWN behind, descending floors.
    """
    elevator = elevators[0]

    assert scheduler.boarding_key(
        elevator,
        pickup_floor,
        requested_direction,
        elevator.DOWN
    ) == expected


def test_boarding_key_rejects_invalid_direction(
    scheduler, elevators
):
    """
    Invalid initial direction must raise ValueError.
    """
    with pytest.raises(
        ValueError,
        match="Invalid elevator direction"
    ):
        scheduler.boarding_key(
            elevators[0],
            pickup_floor=8,
            requested_direction=1,
            initial_direction=99
        )


# ========================================================
# Boarding-order comparisons
# ========================================================

def test_upward_sweep_orders_floors_ascending(
    scheduler, elevators
):
    """
    During an upward sweep, lower pickup floors
    must be served before higher pickup floors.
    """
    elevator = elevators[0]

    key7 = scheduler.boarding_key(
        elevator, 7, elevator.UP, elevator.UP
    )
    key10 = scheduler.boarding_key(
        elevator, 10, elevator.UP, elevator.UP
    )

    assert key7 < key10


def test_downward_sweep_orders_floors_descending(
    scheduler, elevators
):
    """
    During a downward sweep, higher pickup floors
    must be served before lower pickup floors.
    """
    elevator = elevators[0]

    key4 = scheduler.boarding_key(
        elevator, 4, elevator.DOWN, elevator.DOWN
    )
    key2 = scheduler.boarding_key(
        elevator, 2, elevator.DOWN, elevator.DOWN
    )

    assert key4 < key2


def test_upward_sweep_precedes_reverse_sweep(
    scheduler, elevators
):
    """
    Current upward sweep requests must precede
    reverse-direction requests.
    """
    elevator = elevators[0]

    upward = scheduler.boarding_key(
        elevator, 10, elevator.UP, elevator.UP
    )
    downward = scheduler.boarding_key(
        elevator, 12, elevator.DOWN, elevator.UP
    )

    assert upward < downward


def test_second_reverse_sweep_is_last(
    scheduler, elevators
):
    """
    Upward passengers behind the elevator are
    served after the downward reverse sweep.
    """
    elevator = elevators[0]

    downward = scheduler.boarding_key(
        elevator, 3, elevator.DOWN, elevator.UP
    )
    upward_behind = scheduler.boarding_key(
        elevator, 2, elevator.UP, elevator.UP
    )

    assert downward < upward_behind


# ========================================================
# Passengers boarding after incoming passenger
# ========================================================

def test_no_waiting_passengers_board_after(
    scheduler, elevators, passenger
):
    """
    An elevator with no existing waiting passengers
    must return zero.
    """
    assert scheduler.passengers_boarding_after(
        elevators[0], passenger
    ) == 0


def test_counts_upward_passengers_boarding_after(
    scheduler, elevators, passenger
):
    """
    Elevator at floor 5 moving UP.

    New passenger: floor 8, UP.

    Existing passengers:
      Floor 7 UP: before.
      Floor 10 UP: after.
      Floor 12 UP: after.

    Expected passengers_after = 2.
    """
    elevator = elevators[0]

    add_waiting(elevator, 7, elevator.UP)
    add_waiting(elevator, 10, elevator.UP)
    add_waiting(elevator, 12, elevator.UP)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 2


def test_counts_downward_passengers_boarding_after(
    scheduler, elevators, passenger
):
    """
    New passenger: floor 8, UP.

    Existing downward passengers are served during
    the reverse sweep and therefore board later.
    """
    elevator = elevators[0]

    add_waiting(elevator, 12, elevator.DOWN, count=2)
    add_waiting(elevator, 3, elevator.DOWN, count=3)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 5


def test_counts_both_waiting_directions(
    scheduler, elevators, passenger
):
    """
    Verify that passengers in both waiting queues
    contribute to the boarding-after count.

    New passenger: floor 8 UP.

    Existing:
      Floor 7 UP: before.
      Floor 10 UP: after (2).
      Floor 12 DOWN: after (3).
      Floor 2 UP: after (4).

    Expected: 2 + 3 + 4 = 9.
    """
    elevator = elevators[0]

    add_waiting(elevator, 7, elevator.UP, count=1)
    add_waiting(elevator, 10, elevator.UP, count=2)
    add_waiting(elevator, 12, elevator.DOWN, count=3)
    add_waiting(elevator, 2, elevator.UP, count=4)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 9


def test_same_floor_same_direction_not_counted(
    scheduler, elevators, passenger
):
    """
    Existing passengers at the same pickup floor
    and direction have identical boarding keys.

    They are treated as boarding together.
    """
    elevator = elevators[0]

    add_waiting(elevator, 8, elevator.UP, count=5)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 0


def test_same_floor_opposite_direction_counted(
    scheduler, elevators, passenger
):
    """
    Passengers at the same floor travelling in the
    opposite direction board during another sweep.

    New passenger: floor 8 UP.
    Existing passengers: floor 8 DOWN.

    Expected: all existing passengers board later.
    """
    elevator = elevators[0]

    add_waiting(elevator, 8, elevator.DOWN, count=3)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 3


def test_passengers_before_not_counted(
    scheduler, elevators, passenger
):
    """
    Existing passengers boarding before the new
    passenger must not contribute to cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, 6, elevator.UP, count=2)
    add_waiting(elevator, 7, elevator.UP, count=3)

    assert scheduler.passengers_boarding_after(
        elevator, passenger
    ) == 0


def test_downward_elevator_counts_later_passengers(
    scheduler, elevators
):
    """
    Elevator at floor 10 moving DOWN.

    New passenger: floor 6 DOWN.

    Existing:
      Floor 8 DOWN: before.
      Floor 3 DOWN: after (2).
      Floor 4 UP: after (3).
      Floor 12 DOWN: after (4).

    Expected: 9.
    """
    elevator = elevators[0]
    elevator.current_floor = 10
    elevator.direction = elevator.DOWN

    new_passenger = make_passenger(
        "NEW", source=6, direction=elevator.DOWN
    )

    add_waiting(elevator, 8, elevator.DOWN, count=1)
    add_waiting(elevator, 3, elevator.DOWN, count=2)
    add_waiting(elevator, 4, elevator.UP, count=3)
    add_waiting(elevator, 12, elevator.DOWN, count=4)

    assert scheduler.passengers_boarding_after(
        elevator, new_passenger
    ) == 9


# ========================================================
# Fairness cost
# ========================================================

def test_empty_elevator_cost_zero(
    scheduler, elevators, passenger
):
    """
    An elevator with no waiting passengers has cost zero.

    The denominator is one, avoiding division by zero.
    """
    assert scheduler.cost(elevators[0], passenger) == 0.0


def test_all_existing_passengers_board_before_new(
    scheduler, elevators, passenger
):
    """
    When all existing passengers board before the
    incoming passenger, fairness cost is zero.
    """
    elevator = elevators[0]

    add_waiting(elevator, 6, elevator.UP, count=2)
    add_waiting(elevator, 7, elevator.UP, count=3)

    assert scheduler.cost(elevator, passenger) == 0.0


def test_all_existing_passengers_board_after_new(
    scheduler, elevators, passenger
):
    """
    When all five existing passengers board after
    the incoming passenger:

        cost = 5 / (5 + 1)
    """
    elevator = elevators[0]

    add_waiting(elevator, 10, elevator.UP, count=2)
    add_waiting(elevator, 12, elevator.DOWN, count=3)

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(5 / 6)


def test_mixed_boarding_order_cost(
    scheduler, elevators, passenger
):
    """
    Existing waiting passengers:
      1 boards before.
      2 board after.
      3 board after.
      4 board after.

    Total waiting = 10.
    Passengers after = 9.

    Expected cost = 9 / 11.
    """
    elevator = elevators[0]

    add_waiting(elevator, 7, elevator.UP, count=1)
    add_waiting(elevator, 10, elevator.UP, count=2)
    add_waiting(elevator, 12, elevator.DOWN, count=3)
    add_waiting(elevator, 2, elevator.UP, count=4)

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(9 / 11)


def test_cost_is_between_zero_and_one(
    scheduler, elevators, passenger
):
    """
    The fairness cost must lie in [0, 1).

    Because the denominator includes the incoming
    passenger, cost cannot reach one.
    """
    elevator = elevators[0]

    add_waiting(elevator, 10, elevator.UP, count=10)
    add_waiting(elevator, 12, elevator.DOWN, count=10)

    cost = scheduler.cost(elevator, passenger)

    assert 0 <= cost < 1


# ========================================================
# Elevator selection
# ========================================================

def test_select_elevator_with_lowest_fairness_cost(
    scheduler, elevators, passenger
):
    """
    Verify minimum-cost selection.

    Elevator 0:
      5 passengers board after new.
      Cost = 5/6.

    Elevator 1:
      5 passengers board before new.
      Cost = 0.

    Elevator 2:
      2 passengers board after new.
      Cost = 2/3.

    Expected: Elevator 1.
    """
    add_waiting(elevators[0], 10, elevators[0].UP, count=5)
    add_waiting(elevators[1], 6, elevators[1].UP, count=5)
    add_waiting(elevators[2], 10, elevators[2].UP, count=2)

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_tie_selects_first_eligible(
    scheduler, elevators, passenger
):
    """
    When all fairness costs are equal, select the
    first eligible elevator.
    """
    assert scheduler.select_elevator(
        passenger
    ) is elevators[0]


def test_tie_respects_eligible_order(
    scheduler, mock_system, elevators, passenger
):
    """
    Tie-breaking follows System.eligible_elevators()
    order rather than elevator IDs.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_ineligible_elevator_not_selected(
    scheduler, mock_system, elevators, passenger
):
    """
    An ineligible elevator cannot be selected,
    even when its fairness cost is lower.
    """
    add_waiting(elevators[1], 10, elevators[1].UP, count=5)
    add_waiting(elevators[2], 10, elevators[2].UP, count=2)

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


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

def test_cost_changes_when_waiting_passenger_added(
    scheduler, elevators, passenger
):
    """
    Adding an existing passenger who would board after
    the new passenger must increase the fairness cost.
    """
    elevator = elevators[0]

    assert scheduler.cost(elevator, passenger) == 0

    add_waiting(elevator, 10, elevator.UP, count=1)

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(1 / 2)


def test_cost_changes_when_waiting_passenger_removed(
    scheduler, elevators, passenger
):
    """
    Removing a passenger who would board after the
    new passenger must decrease the fairness cost.
    """
    elevator = elevators[0]

    add_waiting(elevator, 10, elevator.UP, count=2)

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(2 / 3)

    elevator.waiting_up.pop_next(10)

    assert scheduler.cost(
        elevator, passenger
    ) == pytest.approx(1 / 2)


# ========================================================
# State preservation
# ========================================================

def test_cost_does_not_modify_waiting_queues(
    scheduler, elevators, passenger
):
    """
    Cost evaluation must not modify waiting queues.
    """
    elevator = elevators[0]

    add_waiting(elevator, 7, elevator.UP, count=2)
    add_waiting(elevator, 12, elevator.DOWN, count=3)

    before_up = elevator.waiting_up.count()
    before_down = elevator.waiting_down.count()

    scheduler.cost(elevator, passenger)

    assert elevator.waiting_up.count() == before_up
    assert elevator.waiting_down.count() == before_down


def test_selection_does_not_register_passenger(
    scheduler, elevators, passenger
):
    """
    Passenger registration remains System's responsibility.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_selection_does_not_modify_elevator_state(
    scheduler, elevators, passenger
):
    """
    Elevator selection must not modify elevator
    position or direction.
    """
    for i, elevator in enumerate(elevators):
        elevator.current_floor = 5 + i
        elevator.direction = elevator.UP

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
# Reset and determinism
# ========================================================

def test_reset_preserves_system(
    scheduler, mock_system
):
    """
    Reset must preserve the attached System reference.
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


def test_repeated_selection_same_state(
    scheduler, elevators, passenger
):
    """
    Repeated selection must produce the same result
    when elevator state and waiting queues are unchanged.
    """
    add_waiting(elevators[0], 10, elevators[0].UP, count=5)
    add_waiting(elevators[1], 6, elevators[1].UP, count=5)
    add_waiting(elevators[2], 10, elevators[2].UP, count=2)

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[1]
