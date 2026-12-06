from unittest.mock import Mock, call

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_max_wait_time_scheduler import (
    EstimatedMaxWaitTimeScheduler
)


# ========================================================
# Helper functions
# ========================================================

def make_passenger(request_time):
    """
    Create a mocked passenger with a specified request time.

    Only request_time is required because the scheduler
    calculates elapsed waiting time without inspecting
    passenger source, destination, or direction.

    Args:
        request_time:
            Simulation time at which the passenger
            requested elevator service.

    Returns:
        Mock passenger with the requested timestamp.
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
    Add a passenger to an elevator's waiting collection.

    Args:
        elevator:
            Elevator receiving the passenger.

        floor:
            Passenger pickup floor.

        request_time:
            Time the passenger requested service.

        direction:
            "up" or "down".

    Returns:
        The passenger added to the collection.

    This helper uses the real PassengerCollection.add()
    interface, ensuring tests reflect the simulator's
    floor-grouped passenger queues.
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
    Create three mocked elevators.

    Each elevator contains independent, initially empty
    waiting-up and waiting-down collections.

    The scheduler only inspects these collections,
    so actual Elevator instances are unnecessary.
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

    The simulation starts at time 100.

    All elevators are eligible by default.

    Individual tests can change:
      - System.current_time.
      - Eligible elevators.
      - Waiting passenger collections.
    """

    system = Mock()

    system.elevators = elevators
    system.current_time = 100

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct a fresh EstimatedMaxWaitTimeScheduler.

    The scheduler inherits its constructor from
    BaseScheduler through CostBasedScheduler.
    """

    return EstimatedMaxWaitTimeScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a new passenger requesting elevator service.

    The new passenger is not included in the cost
    calculation because they have not yet been assigned
    to an elevator.
    """

    return Mock()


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

    assert isinstance(scheduler, EstimatedMaxWaitTimeScheduler)
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that elevator selection is inherited from
    CostBasedScheduler.

    The concrete scheduler should only implement
    its cost calculation rather than duplicate
    the common selection algorithm.
    """

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_cost_is_implemented_by_concrete_scheduler(scheduler):
    """
    Verify that the concrete scheduler implements
    its own cost() method.

    This satisfies the abstract interface defined
    by CostBasedScheduler.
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
    An elevator with no waiting passengers must
    have a maximum elapsed waiting time of zero.
    """

    assert scheduler.estimate_max_wait_time(
        elevators[0]
    ) == 0


def test_empty_up_queue_returns_zero(scheduler, elevators):
    """
    Verify that an empty upward waiting collection
    contributes nothing to the maximum waiting time.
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
    Verify that an empty downward waiting collection
    contributes nothing to the maximum waiting time.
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
    Verify elapsed waiting-time calculations.

    With current_time = 100:

        elapsed_wait = 100 - request_time

    The single waiting passenger determines
    the maximum waiting time.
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
    Verify that downward waiting passengers are
    included in the maximum waiting-time calculation.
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
    Verify that the oldest upward waiting passenger
    determines the maximum elapsed waiting time.

    Current time: 100

    Request times:
        90 -> wait 10
        60 -> wait 40
        80 -> wait 20

    Expected maximum: 40
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 8, 80, "up")

    assert scheduler.estimate_max_wait_time(elevator) == 40


def test_multiple_downward_passengers(scheduler, elevators):
    """
    Verify maximum waiting time across multiple
    downward waiting passengers.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 95, "down")
    add_waiting_passenger(elevator, 12, 50, "down")
    add_waiting_passenger(elevator, 10, 75, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 50


def test_passengers_in_both_directions(scheduler, elevators):
    """
    Verify that waiting_up and waiting_down are
    both considered.

    Current time: 100

    Upward passengers:
        request 90 -> wait 10
        request 70 -> wait 30

    Downward passengers:
        request 40 -> wait 60
        request 80 -> wait 20

    Expected maximum: 60
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 70, "up")

    add_waiting_passenger(elevator, 15, 40, "down")
    add_waiting_passenger(elevator, 12, 80, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 60


def test_oldest_passenger_in_up_queue(scheduler, elevators):
    """
    Verify that the maximum can come from waiting_up,
    rather than waiting_down.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 20, "up")
    add_waiting_passenger(elevator, 15, 60, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 80


def test_oldest_passenger_in_down_queue(scheduler, elevators):
    """
    Verify that the maximum can come from waiting_down.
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
    Verify that all passengers at a floor are examined.

    PassengerCollection stores a FIFO queue at each floor.

    The maximum waiting time must not depend on
    the position of a passenger within that queue.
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
    passenger queue rather than only its first entry.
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
    Verify that the calculation uses System.current_time
    rather than a fixed timestamp.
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
    Verify that the estimated maximum waiting time
    increases as simulation time advances.

    Passenger request times remain unchanged.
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
    Verify that an empty elevator still has zero cost
    even when the simulation clock advances.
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
    A passenger whose request was submitted at
    the current simulation time has waited zero steps.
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

    The new passenger is not included in the calculation.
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

    estimate.assert_called_once_with(
        elevators[0]
    )


def test_cost_ignores_new_passenger(
    scheduler,
    elevators
):
    """
    Verify that the incoming passenger does not
    influence the current waiting-time cost.

    The scheduler considers only passengers already
    present in the elevator's waiting collections.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")

    new_passenger1 = make_passenger(0)
    new_passenger2 = make_passenger(100)

    assert scheduler.cost(elevator, new_passenger1) == 20
    assert scheduler.cost(elevator, new_passenger2) == 20


# ========================================================
# Elevator selection
# ========================================================

def test_select_elevator_with_smallest_max_wait(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the elevator with the smallest
    maximum elapsed waiting time is selected.

    Current time: 100

    Elevator 0:
        Oldest request = 60 -> cost 40

    Elevator 1:
        Oldest request = 90 -> cost 10

    Elevator 2:
        Oldest request = 75 -> cost 25

    Expected: Elevator 1
    """

    add_waiting_passenger(elevators[0], 5, 60, "up")
    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[2], 5, 75, "up")

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_empty_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that an elevator with no waiting passengers
    is preferred over elevators with positive costs.

    An empty waiting collection has cost zero.
    """

    add_waiting_passenger(elevators[0], 5, 50, "up")
    add_waiting_passenger(elevators[1], 5, 80, "up")

    # Elevator 2 has no waiting passengers.
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that equal costs are resolved using
    the order returned by System.eligible_elevators().
    """

    add_waiting_passenger(elevators[0], 5, 80, "up")
    add_waiting_passenger(elevators[1], 5, 80, "up")
    add_waiting_passenger(elevators[2], 5, 80, "up")

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_tie_uses_eligible_order(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that the scheduler does not reorder
    eligible elevators when costs are equal.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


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
    Verify that ineligible elevators cannot be selected.

    Elevator 0 has the lowest cost but is ineligible.
    """

    add_waiting_passenger(elevators[1], 5, 70, "up")
    add_waiting_passenger(elevators[2], 5, 90, "up")

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_eligibility_checked_for_each_request(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligibility is retrieved separately
    for every passenger request.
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
    Verify that the shared CostBasedScheduler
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

def test_estimation_does_not_remove_passengers(
    scheduler,
    elevators
):
    """
    Verify that estimating waiting time does not
    remove or modify passengers in either queue.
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
    Verify that the scheduler only selects an elevator.

    System remains responsible for registering
    the incoming passenger.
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


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that unchanged elevator state produces
    the same selection on repeated calls.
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
    Verify that separate scheduler instances
    produce identical results given the same
    System state.
    """

    scheduler1 = EstimatedMaxWaitTimeScheduler(mock_system)
    scheduler2 = EstimatedMaxWaitTimeScheduler(mock_system)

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
    Verify that resetting the scheduler preserves
    the original System reference.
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

def test_oldest_request_not_lowest_floor(
    scheduler,
    elevators
):
    """
    Verify that the scheduler does not confuse
    floor ordering with request-time ordering.

    PassengerCollection.floors() returns sorted floors,
    but the maximum wait depends on request timestamps.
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
    Verify that multiple passengers with identical
    request times produce the expected maximum wait.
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
    Verify that the maximum wait is zero when
    every passenger arrived at the current time.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 100, "up")
    add_waiting_passenger(elevator, 5, 100, "up")
    add_waiting_passenger(elevator, 15, 100, "down")

    assert scheduler.estimate_max_wait_time(elevator) == 0
