from abc import ABC
from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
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
    Create three mocked elevators.

    Actual Elevator objects are unnecessary because
    these tests focus on combining estimates and
    selecting the minimum-cost eligible elevator.
    """
    return [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System.

    All elevators are eligible by default.
    Individual tests may override eligibility.
    """
    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    system.current_time = 0
    return system


@pytest.fixture
def scheduler(mock_system):
    """Create a fresh total-time scheduler."""
    return EstimatedTotalTimeScheduler(mock_system)


@pytest.fixture
def passenger():
    """Create a mocked passenger request."""
    return Mock()


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that EstimatedTotalTimeScheduler inherits
    from both estimation schedulers and CostBasedScheduler.
    """
    assert isinstance(scheduler, BaseScheduler)
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, EstimatedWaitTimeScheduler)
    assert isinstance(scheduler, EstimatedTravelTimeScheduler)
    assert scheduler.system is mock_system


def test_constructor_calls_base_scheduler_once(
    mock_system,
    monkeypatch
):
    """
    Verify cooperative multiple inheritance initializes
    BaseScheduler exactly once.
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
    Verify the expected method resolution order.

    CostBasedScheduler now sits between the estimation
    schedulers and BaseScheduler.
    """
    assert EstimatedTotalTimeScheduler.__mro__ == (
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        CostBasedScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_inherited_estimation_methods(scheduler):
    """
    Verify that waiting-time and travel-time estimation
    are inherited from the correct parent classes.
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


def test_inherits_shared_elevator_selection(scheduler):
    """
    Verify that select_elevator() comes from
    CostBasedScheduler rather than being duplicated.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_total_time_cost_is_concrete_override(scheduler):
    """
    Verify that EstimatedTotalTimeScheduler implements
    its own cost() method.

    Without this override, Python would inherit
    EstimatedWaitTimeScheduler.cost() first.
    """
    assert (
        scheduler.cost.__func__
        is EstimatedTotalTimeScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not EstimatedWaitTimeScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not EstimatedTravelTimeScheduler.cost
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
    Verify that total time equals waiting time plus
    travel time for different numeric inputs.
    """
    elevator = elevators[0]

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
    Verify that each estimator is called exactly once.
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

    assert scheduler.estimate_total_time(
        elevator,
        passenger
    ) == 23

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
    Verify that both estimators receive the same
    elevator and passenger objects.
    """
    received = []

    def estimate_wait(elevator, request):
        received.append(("wait", elevator, request))
        return 5

    def estimate_travel(elevator, request):
        received.append(("travel", elevator, request))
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

    assert scheduler.estimate_total_time(
        elevators[0],
        passenger
    ) == 15

    assert received == [
        ("wait", elevators[0], passenger),
        ("travel", elevators[0], passenger),
    ]


# ========================================================
# Cost function
# ========================================================

@pytest.mark.parametrize(
    "estimated_total",
    [0, 7, 15.5, 100]
)
def test_cost_delegates_to_estimate_total_time(
    scheduler,
    elevators,
    passenger,
    monkeypatch,
    estimated_total
):
    """
    Verify that cost() returns the result of
    estimate_total_time() without modifying it.
    """
    estimate = Mock(return_value=estimated_total)

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        estimate
    )

    result = scheduler.cost(
        elevators[1],
        passenger
    )

    assert result == estimated_total

    estimate.assert_called_once_with(
        elevators[1],
        passenger
    )


def test_selection_uses_concrete_total_time_cost(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that CostBasedScheduler.select_elevator()
    dispatches to EstimatedTotalTimeScheduler.cost().
    """
    costs = {
        0: 8,
        1: 2,
        2: 5,
    }

    mock_cost = Mock(
        side_effect=lambda e, p: costs[e.id]
    )

    monkeypatch.setattr(
        scheduler,
        "cost",
        mock_cost
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]
    assert mock_cost.call_count == 3

    for elevator in elevators:
        mock_cost.assert_any_call(
            elevator,
            passenger
        )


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
    Verify minimum total-time selection.

    Elevator 0: Wait 2, Travel 20, Total 22
    Elevator 1: Wait 8, Travel 10, Total 18
    Elevator 2: Wait 5, Travel 15, Total 20

    Elevator 1 should be selected.
    """
    waiting_times = {
        0: 2,
        1: 8,
        2: 5,
    }

    travel_times = {
        0: 20,
        1: 10,
        2: 15,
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

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_wait_time_alone_does_not_determine_selection(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the smallest waiting time does not
    necessarily produce the smallest total time.
    """
    waiting_times = {
        0: 1,
        1: 10,
        2: 8,
    }

    travel_times = {
        0: 30,
        1: 5,
        2: 15,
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

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_travel_time_alone_does_not_determine_selection(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the smallest travel time does not
    necessarily produce the smallest total time.
    """
    waiting_times = {
        0: 20,
        1: 2,
        2: 10,
    }

    travel_times = {
        0: 5,
        1: 12,
        2: 10,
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

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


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
    regardless of its estimated cost.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    estimate = Mock(return_value=100)

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        estimate
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    estimate.assert_called_once_with(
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
    Verify that the cost function is evaluated only
    for eligible elevators.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    evaluated = []

    costs = {
        0: 20,
        2: 10,
    }

    def estimate(elevator, request):
        evaluated.append(elevator.id)
        return costs[elevator.id]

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
        elevators[1],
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
    Verify that equal costs select the first
    eligible elevator.
    """
    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 20
    )

    assert scheduler.select_elevator(
        passenger
    ) is elevators[0]


def test_tie_uses_eligible_list_order(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that tie-breaking follows the order returned
    by System.eligible_elevators().
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    monkeypatch.setattr(
        scheduler,
        "estimate_total_time",
        lambda e, p: 15
    )

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


# ========================================================
# Error handling
# ========================================================

def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the shared selection method raises
    ValueError when no elevators are eligible.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_empty_system():
    """
    Verify that selection fails for an empty
    mocked System.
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
    Verify that selection does not register passengers
    with any elevator.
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
    Verify that elevator position and direction remain
    unchanged during selection.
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
    Verify that unchanged elevator state produces
    the same selection on repeated calls.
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
    Verify that separate scheduler instances produce
    identical results given identical state.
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

    assert scheduler1.select_elevator(
        passenger
    ) is elevators[0]

    assert scheduler2.select_elevator(
        passenger
    ) is elevators[0]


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
    Verify that the original passenger object is
    forwarded to System.eligible_elevators().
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
    Verify that selection returns the original
    Elevator object rather than a copy.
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
    Verify that the scheduler retains its original
    System reference.
    """
    assert scheduler.system is mock_system


# ========================================================
# Reset behavior
# ========================================================

def test_reset_preserves_scheduler_configuration(
    scheduler,
    mock_system
):
    """
    Verify that the inherited reset() method preserves
    the System reference and scheduler state.

    EstimatedTotalTimeScheduler does not maintain
    assignment history.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()

    assert scheduler.system is mock_system
    assert scheduler.__dict__ == original_state


def test_reset_is_idempotent(scheduler):
    """
    Verify that repeated resets leave the scheduler
    in the same state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state
