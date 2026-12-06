from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_max_wait_time_scheduler import (
    EstimatedMaxWaitTimeScheduler,
)


# ========================================================
# Helper functions
# ========================================================

def make_passenger(request_time):
    """
    Create a mocked passenger with a specified request time.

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
    Add a passenger to the appropriate waiting collection.

    Args:
        elevator:
            Elevator receiving the passenger.

        floor:
            Passenger pickup floor.

        request_time:
            Simulation time at which the request arrived.

        direction:
            Either "up" or "down".

    Returns:
        Passenger added to the collection.

    The real PassengerCollection.add() method is used.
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
    Create three mocked elevators with independent
    waiting passenger collections.

    Actual Elevator objects are unnecessary because
    the scheduler only examines waiting queues.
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
    Create a mocked System containing three elevators.

    Current simulation time is initialized to 100.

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
    Create and attach a fresh EstimatedMaxWaitTimeScheduler.

    The constructor takes no System argument.

    System is attached separately using set_system().
    """
    scheduler = EstimatedMaxWaitTimeScheduler()
    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger():
    """
    Create a new incoming passenger request.

    The incoming passenger is not yet registered
    with any elevator.
    """
    return Mock()


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify inheritance and System attachment.
    """
    assert isinstance(
        scheduler,
        EstimatedMaxWaitTimeScheduler
    )

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that select_elevator() is inherited from
    CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_cost_is_implemented_by_concrete_scheduler(scheduler):
    """
    Verify that the concrete scheduler implements cost().
    """
    assert (
        scheduler.cost.__func__
        is EstimatedMaxWaitTimeScheduler.cost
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
    An elevator with no waiting passengers has zero
    maximum elapsed waiting time.
    """
    assert scheduler.estimate_max_wait_time(
        elevators[0]
    ) == 0


def test_empty_up_queue_returns_zero(scheduler, elevators):
    """
    Verify that an empty upward queue contributes nothing
    while downward waiting passengers are counted.
    """
    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=10,
        request_time=70,
        direction="down"
    )

    assert elevator.waiting_up.is_empty()
    assert scheduler.estimate_max_wait_time(elevator) == 30


def test_empty_down_queue_returns_zero(scheduler, elevators):
    """
    Verify that an empty downward queue contributes nothing
    while upward waiting passengers are counted.
    """
    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=5,
        request_time=80,
        direction="up"
    )

    assert elevator.waiting_down.is_empty()
    assert scheduler.estimate_max_wait_time(elevator) == 20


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
    Verify elapsed waiting-time calculation:

        current_time - request_time

    With one passenger, the maximum equals
    that passenger's waiting time.
    """
    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=5,
        request_time=request_time,
        direction="up"
    )

    assert scheduler.estimate_max_wait_time(
        elevator
    ) == expected_wait


def test_single_downward_passenger(scheduler, elevators):
    """
    Verify that downward waiting passengers contribute
    to the maximum waiting time.
    """
    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=15,
        request_time=65,
        direction="down"
    )

    assert scheduler.estimate_max_wait_time(elevator) == 35


# ========================================================
# Multiple passengers
# ========================================================

def test_multiple_upward_passengers(scheduler, elevators):
    """
    The oldest upward waiting passenger determines
    the maximum elapsed waiting time.

    Waits: 10, 40, 20.
    Expected maximum: 40.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 8, 80, "up")

    assert scheduler.estimate_max_wait_time(elevator) == 40


def test_multiple_downward_passengers(scheduler, elevators):
    """
    Verify the maximum across downward waiting passengers.

    Waits: 5, 50, 25.
    Expected maximum: 50.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 95, "down")
    add_waiting_passenger(elevator, 12, 50, "down")
    add_waiting_passenger(elevator, 10, 75, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 50


def test_passengers_in_both_directions(scheduler, elevators):
    """
    Verify that both waiting queues are examined.

    Upward waits: 10, 30.
    Downward waits: 60, 20.

    Expected maximum: 60.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 70, "up")

    add_waiting_passenger(elevator, 15, 40, "down")
    add_waiting_passenger(elevator, 12, 80, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 60


def test_oldest_passenger_in_up_queue(scheduler, elevators):
    """
    Verify that the maximum waiting time can come
    from the upward waiting collection.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 20, "up")
    add_waiting_passenger(elevator, 15, 60, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 80


def test_oldest_passenger_in_down_queue(scheduler, elevators):
    """
    Verify that the maximum waiting time can come
    from the downward waiting collection.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")
    add_waiting_passenger(elevator, 15, 10, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 90


# ========================================================
# Multiple passengers at the same floor
# ========================================================

def test_multiple_passengers_same_floor(scheduler, elevators):
    """
    Verify that all passengers at a pickup floor
    are examined, not just the first passenger.

    Request times: 90, 40, 70.
    Expected maximum: 60.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 90, "up")
    add_waiting_passenger(elevator, 5, 40, "up")
    add_waiting_passenger(elevator, 5, 70, "up")

    assert elevator.waiting_up.count(5) == 3
    assert scheduler.estimate_max_wait_time(elevator) == 60


def test_oldest_passenger_last_in_queue(scheduler, elevators):
    """
    Verify that the scheduler examines the entire
    queue rather than only its first entry.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 95, "up")
    add_waiting_passenger(elevator, 5, 80, "up")
    add_waiting_passenger(elevator, 5, 10, "up")

    assert scheduler.estimate_max_wait_time(elevator) == 90


def test_same_floor_both_directions(scheduler, elevators):
    """
    Verify that upward and downward passengers
    at the same floor are treated independently.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 10, 80, "up")
    add_waiting_passenger(elevator, 10, 30, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 70


# ========================================================
# Current simulation time
# ========================================================

def test_uses_system_current_time(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that the scheduler reads System.current_time
    rather than using a fixed timestamp.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 20, "up")

    mock_system.current_time = 50
    assert scheduler.estimate_max_wait_time(elevator) == 30

    mock_system.current_time = 100
    assert scheduler.estimate_max_wait_time(elevator) == 80


def test_waiting_time_increases_with_simulation_time(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that waiting time increases as the
    simulation clock advances.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 10, "up")

    mock_system.current_time = 20
    first = scheduler.estimate_max_wait_time(elevator)

    mock_system.current_time = 30
    second = scheduler.estimate_max_wait_time(elevator)

    assert first == 10
    assert second == 20
    assert second - first == 10


def test_no_waiting_passengers_at_later_time(
    scheduler,
    mock_system,
    elevators
):
    """
    An empty elevator has zero waiting-time cost
    regardless of simulation time.
    """
    mock_system.current_time = 1000

    assert scheduler.estimate_max_wait_time(
        elevators[0]
    ) == 0


def test_passenger_request_at_current_time(
    scheduler,
    elevators
):
    """
    A passenger requesting service at the current
    simulation time has waited zero steps.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 100, "up")

    assert scheduler.estimate_max_wait_time(elevator) == 0


# ========================================================
# Cost function
# ========================================================

def test_cost_delegates_to_estimate_max_wait_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() delegates directly to
    estimate_max_wait_time().
    """
    estimate = Mock(return_value=42)

    monkeypatch.setattr(
        scheduler,
        "estimate_max_wait_time",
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
    Verify that the incoming passenger does not
    influence the existing waiting-time cost.

    Only passengers already present in the waiting
    collections are included.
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

def test_select_elevator_with_smallest_max_wait(
    scheduler,
    elevators,
    passenger
):
    """
    Select the elevator with the smallest maximum
    elapsed waiting time.

    E0: 40
    E1: 10
    E2: 25

    Expected: E1.
    """
    add_waiting_passenger(elevators[0], 5, 60, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 75, "up")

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
    Verify that eligibility is checked independently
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
    Estimating waiting time must not remove or modify
    passengers in either queue.
    """
    elevator = elevators[0]

    up = add_waiting_passenger(elevator, 5, 80, "up")
    down = add_waiting_passenger(elevator, 15, 60, "down")

    original_up = list(elevator.waiting_up.get(5))
    original_down = list(elevator.waiting_down.get(15))

    scheduler.estimate_max_wait_time(elevator)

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
    Elevator position and direction must remain
    unchanged during scheduler selection.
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
    when elevator state and eligibility are unchanged.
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
    scheduler1 = EstimatedMaxWaitTimeScheduler()
    scheduler2 = EstimatedMaxWaitTimeScheduler()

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
    Reset preserves the original System reference.
    """
    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets do not modify scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


# ========================================================
# Additional edge cases
# ========================================================

def test_oldest_request_not_lowest_floor(
    scheduler,
    elevators
):
    """
    Maximum waiting time depends on request timestamps,
    not pickup-floor ordering.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 95, "up")
    add_waiting_passenger(elevator, 10, 20, "up")
    add_waiting_passenger(elevator, 18, 80, "up")

    assert scheduler.estimate_max_wait_time(elevator) == 80


def test_multiple_passengers_with_identical_request_times(
    scheduler,
    elevators
):
    """
    Multiple passengers with identical request times
    produce the same maximum elapsed waiting time.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 70, "up")
    add_waiting_passenger(elevator, 5, 70, "up")
    add_waiting_passenger(elevator, 15, 70, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 30


def test_all_passengers_requested_at_current_time(
    scheduler,
    elevators
):
    """
    Maximum wait is zero when all passengers
    requested service at the current time.
    """
    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 100, "up")
    add_waiting_passenger(elevator, 5, 100, "up")
    add_waiting_passenger(elevator, 15, 100, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 0


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_unattached():
    """
    Verify that construction requires no System argument.
    """
    scheduler = EstimatedMaxWaitTimeScheduler()

    assert scheduler.system is None


def test_set_system_attaches_original_reference(mock_system):
    """
    Verify that set_system() stores the original System.
    """
    scheduler = EstimatedMaxWaitTimeScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    None is not a valid System attachment.
    """
    scheduler = EstimatedMaxWaitTimeScheduler()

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
    scheduler = EstimatedMaxWaitTimeScheduler()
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
    scheduler = EstimatedMaxWaitTimeScheduler()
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
    the elevator with the lowest maximum waiting time.
    """
    scheduler = EstimatedMaxWaitTimeScheduler()
    scheduler.set_system(mock_system)

    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 70, "up")

    assert scheduler.select_elevator(passenger) is elevators[1]
