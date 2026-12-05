from abc import ABC
from unittest.mock import Mock, patch

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)
from src.schedulers.estimated_total_time_scheduler import (
    EstimatedTotalTimeScheduler
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    Actual Elevator objects are unnecessary because
    these tests focus on combining waiting-time and
    travel-time estimates.

    The individual estimation algorithms are tested
    separately in their respective unit test files.
    """

    return [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System containing three elevators.

    By default, every elevator is eligible for every
    passenger request.

    Individual tests can override eligible_elevators()
    to simulate zoning and express elevator restrictions.
    """

    system = Mock()

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh EstimatedTotalTimeScheduler.

    The constructor receives the System instance,
    consistent with the BaseScheduler interface.
    """

    return EstimatedTotalTimeScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a mocked passenger request.

    The passenger's internal attributes are not required
    when the individual estimators are mocked.
    """

    return Mock()


# ========================================================
# Scheduler initialization
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Inherits from BaseScheduler.
      - Inherits from both estimation schedulers.
      - Retains the original System reference.
    """

    assert isinstance(scheduler, BaseScheduler)

    assert isinstance(
        scheduler,
        EstimatedWaitTimeScheduler
    )

    assert isinstance(
        scheduler,
        EstimatedTravelTimeScheduler
    )

    assert scheduler.system is mock_system


def test_constructor_calls_base_scheduler_once(
    mock_system,
    monkeypatch
):
    """
    Verify that cooperative multiple inheritance
    initializes BaseScheduler exactly once.

    Both parent scheduler constructors use super().

    Python's method resolution order ensures that
    BaseScheduler.__init__() is reached once.
    """

    calls = []

    original_init = BaseScheduler.__init__

    def track_init(self, system):
        calls.append(system)
        original_init(self, system)

    monkeypatch.setattr(
        BaseScheduler,
        "__init__",
        track_init
    )

    scheduler = EstimatedTotalTimeScheduler(mock_system)

    assert calls == [mock_system]

    assert scheduler.system is mock_system


def test_method_resolution_order():
    """
    Verify the expected Python method resolution order.

    The scheduler inherits:
      - Waiting-time estimation from EstimatedWaitTimeScheduler.
      - Travel-time estimation from EstimatedTravelTimeScheduler.

    Both implementations ultimately inherit BaseScheduler,
    which itself inherits from ABC.

    Expected MRO:

      1. EstimatedTotalTimeScheduler
      2. EstimatedWaitTimeScheduler
      3. EstimatedTravelTimeScheduler
      4. BaseScheduler
      5. ABC
      6. object

    This ensures that the correct estimation methods
    are inherited without duplicating their implementations.
    """

    mro = EstimatedTotalTimeScheduler.__mro__

    assert mro == (
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_inherited_estimation_methods(scheduler):
    """
    Verify that the scheduler uses the correct inherited
    implementations for waiting-time and travel-time
    estimation.

    This test checks the method definitions rather
    than executing their internal algorithms.
    """

    assert (
        scheduler.estimate_wait_time.__func__
        is EstimatedWaitTimeScheduler.estimate_wait_time
    )

    assert (
        scheduler.get_sweep_endpoint.__func__
        is EstimatedWaitTimeScheduler.get_sweep_endpoint
    )

    assert (
        scheduler.estimate_travel_time.__func__
        is EstimatedTravelTimeScheduler.estimate_travel_time
    )

    assert (
        scheduler.estimate_stops.__func__
        is EstimatedTravelTimeScheduler.estimate_stops
    )


# ========================================================
# Total-time estimation
# ========================================================

@pytest.mark.parametrize(
    "waiting_time,travel_time,expected",
    [
        (0, 0, 0),
        (0, 10, 10),
        (5, 0, 5),
        (5, 10, 15),
        (12, 18, 30),
        (2.5, 7.5, 10.0),
        (100, 200, 300),
    ]
)
def test_estimate_total_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch,
    waiting_time,
    travel_time,
    expected
):
    """
    Verify that total time is calculated as:

        total_time = waiting_time + travel_time

    Test:
      - Zero waiting time.
      - Zero travel time.
      - Positive integer estimates.
      - Floating-point estimates.
      - Large estimates.

    The individual estimation methods are mocked so
    this test isolates the combination logic.
    """

    elevator = elevators[0]

    # Replace inherited estimators with known values.
    mock_wait = Mock(return_value=waiting_time)
    mock_travel = Mock(return_value=travel_time)

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        mock_wait
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        mock_travel
    )

    result = scheduler.estimate_total_time(
        elevator,
        passenger
    )

    assert result == expected

    # Verify that both estimators received the correct
    # elevator and passenger objects.
    mock_wait.assert_called_once_with(
        elevator,
        passenger
    )

    mock_travel.assert_called_once_with(
        elevator,
        passenger
    )


def test_estimate_total_time_calls_both_estimators(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that estimate_total_time() invokes both
    estimation methods exactly once.

    This prevents accidental double-counting.
    """

    elevator = elevators[0]

    mock_wait = Mock(return_value=8)
    mock_travel = Mock(return_value=15)

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        mock_wait
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        mock_travel
    )

    result = scheduler.estimate_total_time(
        elevator,
        passenger
    )

    assert result == 23

    mock_wait.assert_called_once_with(
        elevator,
        passenger
    )

    mock_travel.assert_called_once_with(
        elevator,
        passenger
    )


def test_estimate_total_time_uses_same_passenger(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that both inherited estimators receive
    the same passenger object.

    The scheduler must not copy or modify the passenger.
    """

    elevator = elevators[0]

    received = []

    def estimate_wait(e, p):
        received.append(("wait", e, p))
        return 5

    def estimate_travel(e, p):
        received.append(("travel", e, p))
        return 10

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        estimate_wait
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        estimate_travel
    )

    result = scheduler.estimate_total_time(
        elevator,
        passenger
    )

    assert result == 15

    assert received == [
        ("wait", elevator, passenger),
        ("travel", elevator, passenger)
    ]


# ========================================================
# Elevator selection
# ========================================================

def test_select_elevator_minimum_total_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler selects the elevator
    with the smallest combined waiting and travel time.

    Elevator 0:
        Wait = 2, Travel = 20, Total = 22

    Elevator 1:
        Wait = 8, Travel = 10, Total = 18

    Elevator 2:
        Wait = 5, Travel = 15, Total = 20

    Elevator 1 should be selected.
    """

    waiting_times = {
        0: 2,
        1: 8,
        2: 5
    }

    travel_times = {
        0: 20,
        1: 10,
        2: 15
    }

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        lambda e, p: waiting_times[e.id]
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        lambda e, p: travel_times[e.id]
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_wait_time_alone_does_not_determine_selection(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler does not simply select
    the elevator with the smallest waiting time.

    Elevator 0:
        Wait = 1, Travel = 30, Total = 31

    Elevator 1:
        Wait = 10, Travel = 5, Total = 15

    Elevator 2:
        Wait = 8, Travel = 15, Total = 23

    Elevator 1 should win despite its longer wait.
    """

    waiting_times = {
        0: 1,
        1: 10,
        2: 8
    }

    travel_times = {
        0: 30,
        1: 5,
        2: 15
    }

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        lambda e, p: waiting_times[e.id]
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        lambda e, p: travel_times[e.id]
    )

    assert scheduler.select_elevator(passenger) is elevators[1]


def test_travel_time_alone_does_not_determine_selection(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler does not simply select
    the elevator with the shortest travel time.

    Elevator 0:
        Wait = 20, Travel = 5, Total = 25

    Elevator 1:
        Wait = 2, Travel = 12, Total = 14

    Elevator 2:
        Wait = 10, Travel = 10, Total = 20

    Elevator 1 should win despite its longer travel time.
    """

    waiting_times = {
        0: 20,
        1: 2,
        2: 10
    }

    travel_times = {
        0: 5,
        1: 12,
        2: 10
    }

    monkeypatch.setattr(
        scheduler,
        "estimate_wait_time",
        lambda e, p: waiting_times[e.id]
    )

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        lambda e, p: travel_times[e.id]
    )

    assert scheduler.select_elevator(passenger) is elevators[1]


# ========================================================
# Eligibility-aware scheduling
# ========================================================

def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the only eligible elevator is selected,
    regardless of its estimated total time.

    This is important for zoned and express elevators.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    mock_total = Mock(return_value=100)

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        mock_total
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    mock_total.assert_called_once_with(
        elevators[2],
        passenger
    )

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_ineligible_elevator_not_evaluated(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler evaluates only eligible
    elevators.

    An ineligible elevator must not influence selection,
    even if it would have a shorter estimated time.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    evaluated = []

    estimates = {
        0: 20,
        2: 10
    }

    def estimate(elevator, request):
        evaluated.append(elevator.id)
        return estimates[elevator.id]

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        estimate
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    assert evaluated == [0, 2]


def test_eligibility_changes_between_requests(
    scheduler,
    mock_system,
    elevators,
    monkeypatch
):
    """
    Verify that eligible elevators are retrieved
    separately for each passenger request.

    Different passenger journeys may have different
    eligible elevator sets.
    """

    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3"),
    ]

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]],
        [elevators[1]]
    ]

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 10
    )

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


# ========================================================
# Tie-breaking
# ========================================================

def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the first eligible elevator is selected
    when all elevators have equal estimated total times.
    """

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 20
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_tie_uses_eligible_list_order(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that ties are resolved using the order
    returned by System.eligible_elevators().

    The scheduler does not reorder the eligible list.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 15
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


# ========================================================
# Error handling
# ========================================================

def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the scheduler raises ValueError when
    no elevator can serve the passenger.

    This covers the explicit error branch.
    """

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_empty_system():
    """
    Verify that selection fails when a mocked System
    contains no elevators.

    The real System constructor prevents this condition.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedTotalTimeScheduler(system)

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())


# ========================================================
# Scheduler responsibility
# ========================================================

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler only selects an elevator.

    System remains responsible for registering the
    passenger with the selected elevator.
    """

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 10
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_scheduler_does_not_modify_elevator_state(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that elevator position and direction
    remain unchanged during selection.

    Estimation should inspect state, not modify it.
    """

    for i, elevator in enumerate(elevators):
        elevator.current_floor = i * 10
        elevator.direction = 0

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 10
    )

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
    passenger,
    monkeypatch
):
    """
    Verify that repeated selections produce the
    same result when elevator state is unchanged.

    Unlike round robin and least-recently-assigned
    scheduling, this scheduler maintains no
    assignment history.
    """

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: e.id
    )

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[0]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that two scheduler instances are independent.

    Both retain the same System reference but have
    separate object identities.
    """

    scheduler1 = EstimatedTotalTimeScheduler(mock_system)
    scheduler2 = EstimatedTotalTimeScheduler(mock_system)

    assert scheduler1 is not scheduler2

    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system

    monkeypatch.setattr(
        EstimatedTotalTimeScheduler,
        "estimate_total_time",
        lambda self, e, p: e.id
    )

    assert scheduler1.select_elevator(passenger) is elevators[0]
    assert scheduler2.select_elevator(passenger) is elevators[0]


# ========================================================
# Passenger forwarding
# ========================================================

def test_passenger_forwarded_to_eligibility(
    scheduler,
    mock_system,
    passenger,
    monkeypatch
):
    """
    Verify that the original passenger object is passed
    to System.eligible_elevators().
    """

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 10
    )

    scheduler.select_elevator(passenger)

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the scheduler returns the original
    Elevator object, not a copy or an ID.
    """

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: e.id
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the original System reference is retained
    through cooperative multiple inheritance.
    """

    assert scheduler.system is mock_system
