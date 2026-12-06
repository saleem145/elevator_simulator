from unittest.mock import Mock

import pytest

from src.passenger_collection import PassengerCollection
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_total_wait_time_scheduler import (
    EstimatedTotalWaitTimeScheduler
)


# ========================================================
# Helper functions
# ========================================================

def make_passenger(request_time):
    """
    Create a mocked passenger with a specified request time.

    The scheduler only requires the request_time attribute.

    Args:
        request_time:
            Simulation time at which the passenger
            requested elevator service.

    Returns:
        Mock passenger with the specified request time.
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
            Simulation time at which the request arrived.

        direction:
            Either "up" or "down".

    Returns:
        The passenger added to the collection.

    This helper uses the real PassengerCollection.add()
    method to preserve the simulator's floor-grouped
    passenger queue behavior.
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

    Each elevator has independent waiting-up and
    waiting-down passenger collections.

    The scheduler does not inspect elevator movement,
    capacity, or onboard passenger collections.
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

    Tests may modify current_time or eligibility
    to simulate different operating conditions.
    """

    system = Mock()

    system.elevators = elevators
    system.current_time = 100

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh EstimatedTotalWaitTimeScheduler.

    The scheduler inherits its constructor from
    BaseScheduler through CostBasedScheduler.
    """

    return EstimatedTotalWaitTimeScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a mocked incoming passenger request.

    The incoming passenger is not yet registered
    in any elevator's waiting collection.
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

    assert isinstance(
        scheduler,
        EstimatedTotalWaitTimeScheduler
    )

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that select_elevator() is inherited from
    CostBasedScheduler rather than implemented again.

    All cost-based schedulers share the same
    minimum-cost selection algorithm.
    """

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_cost_implemented_by_concrete_scheduler(scheduler):
    """
    Verify that the concrete scheduler implements
    its own cost() method.

    This satisfies the abstract cost interface
    defined by CostBasedScheduler.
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
    Verify that an elevator with no waiting passengers
    has a total accumulated waiting time of zero.
    """

    assert scheduler.estimate_total_wait_time(
        elevators[0]
    ) == 0


def test_empty_up_queue(scheduler, elevators):
    """
    Verify that an empty upward waiting collection
    contributes nothing to the total waiting time.

    Only downward passengers are present.
    """

    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=15,
        request_time=70,
        direction="down"
    )

    assert elevator.waiting_up.is_empty()

    assert scheduler.estimate_total_wait_time(elevator) == 30


def test_empty_down_queue(scheduler, elevators):
    """
    Verify that an empty downward waiting collection
    contributes nothing to the total waiting time.

    Only upward passengers are present.
    """

    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=5,
        request_time=80,
        direction="up"
    )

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
    Verify the elapsed waiting-time calculation.

    With current_time = 100:

        elapsed_wait = 100 - request_time

    For one passenger, total waiting time equals
    that passenger's elapsed waiting time.
    """

    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=5,
        request_time=request_time,
        direction="up"
    )

    assert scheduler.estimate_total_wait_time(
        elevator
    ) == expected_wait


def test_single_downward_passenger(scheduler, elevators):
    """
    Verify that downward waiting passengers contribute
    to the total waiting-time calculation.
    """

    elevator = elevators[0]

    add_waiting_passenger(
        elevator,
        floor=15,
        request_time=65,
        direction="down"
    )

    assert scheduler.estimate_total_wait_time(elevator) == 35


# ========================================================
# Multiple passengers
# ========================================================

def test_multiple_upward_passengers(scheduler, elevators):
    """
    Verify that waiting times are summed for all
    upward passengers.

    Current time: 100

    Request times:
        90 -> wait 10
        60 -> wait 40
        80 -> wait 20

    Expected total: 70
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 2, 90, "up")
    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 8, 80, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 70


def test_multiple_downward_passengers(scheduler, elevators):
    """
    Verify that waiting times are summed for all
    downward passengers.

    Current time: 100

    Request times:
        95 -> wait 5
        50 -> wait 50
        75 -> wait 25

    Expected total: 80
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 15, 95, "down")
    add_waiting_passenger(elevator, 12, 50, "down")
    add_waiting_passenger(elevator, 10, 75, "down")

    assert scheduler.estimate_total_wait_time(elevator) == 80


def test_passengers_in_both_directions(scheduler, elevators):
    """
    Verify that waiting_up and waiting_down are
    both included in the total waiting-time calculation.

    Current time: 100

    Upward:
        request 90 -> wait 10
        request 70 -> wait 30

    Downward:
        request 40 -> wait 60
        request 80 -> wait 20

    Expected total: 120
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
    Verify that the scheduler calculates the sum
    rather than the maximum individual waiting time.

    Waiting times:
        10, 20, 30

    Total = 60
    Maximum = 30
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
    Verify that each passenger contributes independently
    even when multiple passengers share a pickup floor.

    Current time: 100

    Request times:
        90 -> wait 10
        40 -> wait 60
        70 -> wait 30

    Expected total: 100
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 90, "up")
    add_waiting_passenger(elevator, 5, 40, "up")
    add_waiting_passenger(elevator, 5, 70, "up")

    assert elevator.waiting_up.count(5) == 3

    assert scheduler.estimate_total_wait_time(elevator) == 100


def test_same_floor_both_directions(scheduler, elevators):
    """
    Verify that upward and downward passengers
    at the same floor contribute independently.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 10, 80, "up")
    add_waiting_passenger(elevator, 10, 30, "down")

    # Waits: 20 + 70 = 90
    assert scheduler.estimate_total_wait_time(elevator) == 90


def test_multiple_passengers_identical_request_times(
    scheduler,
    elevators
):
    """
    Verify that passengers with identical request
    times are counted separately.

    Three passengers each waiting 30 steps
    should produce a total of 90.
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
    Verify that the scheduler uses System.current_time
    rather than a fixed timestamp.

    The same passenger should accumulate additional
    waiting time as simulation time advances.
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
    Verify that advancing simulation time by one step
    increases total waiting time by the number of
    waiting passengers.

    Three passengers:
        Time 50 -> total 60
        Time 51 -> total 63

    Each passenger accumulates one additional
    waiting-time unit.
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
    Verify that an empty elevator retains zero cost
    regardless of the current simulation time.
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
    A passenger requesting service at the current
    simulation time contributes zero waiting time.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 100, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 0


def test_all_passengers_requested_at_current_time(
    scheduler,
    elevators
):
    """
    Verify that total waiting time is zero when
    all passengers requested service at the
    current simulation time.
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
    Verify that cost() delegates directly to
    estimate_total_wait_time().

    The new passenger is not included in the
    calculation because they are not yet assigned.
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

    estimate.assert_called_once_with(
        elevators[0]
    )


def test_cost_ignores_new_passenger(
    scheduler,
    elevators
):
    """
    Verify that the incoming passenger does not
    influence the existing waiting-time cost.

    Only passengers already assigned to the
    elevator contribute to the cost.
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

def test_select_elevator_with_smallest_total_wait(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the elevator with the smallest
    accumulated waiting time is selected.

    Current time: 100

    Elevator 0:
        Waits: 40 + 20 = 60

    Elevator 1:
        Waits: 10 + 5 = 15

    Elevator 2:
        Waits: 25 + 15 = 40

    Expected: Elevator 1
    """

    add_waiting_passenger(elevators[0], 5, 60, "up")
    add_waiting_passenger(elevators[0], 8, 80, "up")

    add_waiting_passenger(elevators[1], 5, 90, "up")
    add_waiting_passenger(elevators[1], 15, 95, "down")

    add_waiting_passenger(elevators[2], 5, 75, "up")
    add_waiting_passenger(elevators[2], 15, 85, "down")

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

    An empty elevator has total waiting-time cost zero.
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
    Verify that equal total waiting-time costs
    select the first eligible elevator.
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
    Verify that tie-breaking follows the order
    returned by System.eligible_elevators().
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
    Verify that an ineligible elevator cannot
    be selected even when it has the lowest cost.

    Elevator 0 has zero cost but is ineligible.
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
    Verify that System.eligible_elevators() is called
    separately for each passenger request.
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

def test_estimation_does_not_remove_passengers(
    scheduler,
    elevators
):
    """
    Verify that estimating total waiting time does not
    remove passengers or modify their queues.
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
    Verify that selecting an elevator does not
    register the incoming passenger.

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
    Verify that elevator position and direction
    remain unchanged during selection.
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
    Verify that repeated selections produce the
    same result when elevator state is unchanged.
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
    Verify that separate scheduler instances produce
    identical selections given the same System state.
    """

    scheduler1 = EstimatedTotalWaitTimeScheduler(mock_system)
    scheduler2 = EstimatedTotalWaitTimeScheduler(mock_system)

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
    Verify that reset() preserves the original
    System reference.
    """

    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Verify that repeated resets do not change
    scheduler configuration or state.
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
    Verify that total waiting time depends only
    on passenger request times, not pickup-floor order.

    PassengerCollection.floors() returns sorted floors.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 18, 80, "up")
    add_waiting_passenger(elevator, 2, 95, "up")
    add_waiting_passenger(elevator, 10, 20, "up")

    # Waits: 20 + 5 + 80 = 105
    assert scheduler.estimate_total_wait_time(elevator) == 105


def test_total_waiting_time_after_passenger_removed(
    scheduler,
    elevators
):
    """
    Verify that removing a waiting passenger
    reduces the total accumulated waiting time.

    This tests that the scheduler uses the current
    contents of PassengerCollection rather than
    caching previous estimates.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 60, "up")
    add_waiting_passenger(elevator, 5, 80, "up")

    # Waits: 40 + 20 = 60
    assert scheduler.estimate_total_wait_time(elevator) == 60

    # Remove the first passenger.
    elevator.waiting_up.pop_next(5)

    # Remaining passenger waited 20 steps.
    assert scheduler.estimate_total_wait_time(elevator) == 20


def test_total_waiting_time_after_new_passenger_added(
    scheduler,
    elevators
):
    """
    Verify that adding a new waiting passenger
    immediately changes the total waiting-time cost.

    The scheduler must not cache its previous result.
    """

    elevator = elevators[0]

    add_waiting_passenger(elevator, 5, 80, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 20

    add_waiting_passenger(elevator, 10, 50, "up")

    assert scheduler.estimate_total_wait_time(elevator) == 70
