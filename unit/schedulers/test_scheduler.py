from abc import ABC
from unittest.mock import Mock

import pytest

from src.schedulers import get_scheduler, get_schedulers
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler
)
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)
from src.schedulers.estimated_total_time_scheduler import (
    EstimatedTotalTimeScheduler
)
from src.schedulers.estimated_max_wait_time_scheduler import (
    EstimatedMaxWaitTimeScheduler
)
from src.schedulers.estimated_total_wait_time_scheduler import (
    EstimatedTotalWaitTimeScheduler
)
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
# Registered schedulers
# ========================================================

REGISTERED_SCHEDULERS = [
    ("round_robin_scheduler", RoundRobinScheduler),
    (
        "least_recently_assigned_scheduler",
        LeastRecentlyAssignedScheduler
    ),
    (
        "estimated_wait_time_scheduler",
        EstimatedWaitTimeScheduler
    ),
    (
        "estimated_travel_time_scheduler",
        EstimatedTravelTimeScheduler
    ),
    (
        "estimated_total_time_scheduler",
        EstimatedTotalTimeScheduler
    ),
    (
        "estimated_max_wait_time_scheduler",
        EstimatedMaxWaitTimeScheduler
    ),
    (
        "estimated_total_wait_time_scheduler",
        EstimatedTotalWaitTimeScheduler
    ),
    (
        "passenger_count_onboard_scheduler",
        PassengerCountOnboardScheduler
    ),
    (
        "passenger_count_waiting_scheduler",
        PassengerCountWaitingScheduler
    ),
    (
        "passenger_count_total_scheduler",
        PassengerCountTotalScheduler
    ),
]


COST_BASED_SCHEDULERS = [
    EstimatedWaitTimeScheduler,
    EstimatedTravelTimeScheduler,
    EstimatedTotalTimeScheduler,
    EstimatedMaxWaitTimeScheduler,
    EstimatedTotalWaitTimeScheduler,
    PassengerCountOnboardScheduler,
    PassengerCountWaitingScheduler,
    PassengerCountTotalScheduler,
]


STATEFUL_SCHEDULERS = [
    RoundRobinScheduler,
    LeastRecentlyAssignedScheduler,
]


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def mock_system():
    """
    Create a mocked System with three elevators.

    Schedulers receive a System reference through set_system().

    The elevators are mocked because these tests focus
    on registry behavior, construction, inheritance,
    and reset semantics rather than elevator movement.
    """
    system = Mock()

    system.elevators = [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]

    system.eligible_elevators.return_value = system.elevators
    system.current_time = 0

    return system


# ========================================================
# get_scheduler: Valid lookup
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_valid_scheduler(name, expected_class):
    """
    Verify that every registered scheduler name resolves
    to the correct implementation class.
    """
    result = get_scheduler(name)

    assert result is expected_class
    assert issubclass(result, BaseScheduler)


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_returns_class(name, expected_class):
    """
    Verify that registry lookup returns the class itself,
    not an instantiated scheduler.
    """
    result = get_scheduler(name)

    assert isinstance(result, type)
    assert result is expected_class


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_repeated_scheduler_lookup(name, expected_class):
    """
    Repeated lookups must return the same class object.

    The registry must not dynamically construct new classes.
    """
    first = get_scheduler(name)
    second = get_scheduler(name)

    assert first is second
    assert first is expected_class


# ========================================================
# get_scheduler: Invalid lookup
# ========================================================

@pytest.mark.parametrize(
    "name",
    [
        "invalid_scheduler",
        "nearest_elevator_scheduler",
        "round_robin",
        "estimated_wait_time",
        "estimated_travel_time",
        "estimated_total_time",
        "estimated_max_wait_time",
        "estimated_total_wait_time",
        "onboard_passenger_count",
        "waiting_passenger_count",
        "least_recently_assigned",
        "cost_based_scheduler",
        "CostBasedScheduler",
        "RoundRobinScheduler",
        "EstimatedWaitTimeScheduler",
        "EstimatedTravelTimeScheduler",
        "EstimatedTotalTimeScheduler",
        "EstimatedMaxWaitTimeScheduler",
        "EstimatedTotalWaitTimeScheduler",
        "PassengerCountOnboardScheduler",
        "PassengerCountWaitingScheduler",
        "PassengerCountTotalScheduler",
        "OnboardPassengerCountScheduler",
        "WaitingPassengerCountScheduler",
        "LeastRecentlyAssignedScheduler",
        "onboard_passenger_count_scheduler",
        "waiting_passenger_count_scheduler",
        "",
        None,
        123,
    ]
)
def test_get_invalid_scheduler(name):
    """
    Unsupported scheduler names must return None.

    The registry does not raise an exception for
    an unknown scheduler name.
    """
    assert get_scheduler(name) is None


@pytest.mark.parametrize(
    "name",
    [
        "ROUND_ROBIN_SCHEDULER",
        "Round_Robin_Scheduler",
        "round_robin_scheduler ",
        " round_robin_scheduler",
        "round-robin-scheduler",

        "ESTIMATED_WAIT_TIME_SCHEDULER",
        "estimated_wait_time_scheduler ",
        "estimated-wait-time-scheduler",

        "ESTIMATED_TRAVEL_TIME_SCHEDULER",
        "estimated_travel_time_scheduler ",
        "estimated-travel-time-scheduler",

        "ESTIMATED_TOTAL_TIME_SCHEDULER",
        "estimated_total_time_scheduler ",
        "estimated-total-time-scheduler",

        "ESTIMATED_MAX_WAIT_TIME_SCHEDULER",
        "estimated_max_wait_time_scheduler ",
        "estimated-max-wait-time-scheduler",

        "ESTIMATED_TOTAL_WAIT_TIME_SCHEDULER",
        "estimated_total_wait_time_scheduler ",
        "estimated-total-wait-time-scheduler",

        "PASSENGER_COUNT_ONBOARD_SCHEDULER",
        "passenger_count_onboard_scheduler ",
        "passenger-count-onboard-scheduler",

        "PASSENGER_COUNT_WAITING_SCHEDULER",
        "passenger_count_waiting_scheduler ",
        "passenger-count-waiting-scheduler",

        "PASSENGER_COUNT_TOTAL_SCHEDULER",
        "passenger_count_total_scheduler ",
        "passenger-count-total-scheduler",

        "LEAST_RECENTLY_ASSIGNED_SCHEDULER",
        "least_recently_assigned_scheduler ",
        "least-recently-assigned-scheduler",
    ]
)
def test_scheduler_name_is_exact(name):
    """
    Verify that scheduler names require exact matching.

    The registry does not normalize capitalization,
    whitespace, or separators.
    """
    assert get_scheduler(name) is None


# ========================================================
# Scheduler construction
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_returned_scheduler_can_be_instantiated(
    mock_system,
    name,
    expected_class
):
    """
    Verify that every registered scheduler can be
    constructed without a System argument.

    The scheduler must retain the original System
    reference.
    """
    scheduler_class = get_scheduler(name)

    scheduler = scheduler_class()

    scheduler.set_system(mock_system)
    assert isinstance(scheduler, expected_class)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_does_not_create_instance(
    monkeypatch,
    name,
    expected_class
):
    """
    Verify that registry lookup does not invoke
    scheduler constructors.
    """

    def fail_if_called(self):
        raise AssertionError(
            "Scheduler constructor should not be called"
        )

    monkeypatch.setattr(
        expected_class,
        "__init__",
        fail_if_called
    )

    assert get_scheduler(name) is expected_class


# ========================================================
# Stateful scheduler initialization
# ========================================================

def test_round_robin_initial_index(mock_system):
    """
    Verify that round-robin scheduling starts at
    elevator index zero.
    """
    scheduler = RoundRobinScheduler()
    scheduler.set_system(mock_system)
    assert scheduler.next_elevator == 0
    assert scheduler.system is mock_system


def test_least_recently_assigned_initial_counter(mock_system):
    """
    Verify that the assignment counter starts at zero.
    """
    scheduler = LeastRecentlyAssignedScheduler()
    scheduler.set_system(mock_system)
    assert scheduler.assignment_count == 0


def test_least_recently_assigned_initial_history(mock_system):
    """
    Verify that all elevators initially have an
    assignment sequence of -1.

    This indicates that they have never been assigned
    a passenger.
    """
    scheduler = LeastRecentlyAssignedScheduler()
    scheduler.set_system(mock_system)
    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_least_recently_assigned_single_elevator():
    """
    Verify assignment history for a System containing
    only one elevator.
    """
    system = Mock()
    system.elevators = [Mock(id=0)]

    scheduler = LeastRecentlyAssignedScheduler()

    scheduler.set_system(system)
    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {0: -1}


# ========================================================
# Cost-based scheduler inheritance
# ========================================================

@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_inheritance(scheduler_class):
    """
    Verify that all concrete cost-based schedulers
    inherit from CostBasedScheduler and BaseScheduler.
    """
    assert issubclass(
        scheduler_class,
        CostBasedScheduler
    )

    assert issubclass(
        scheduler_class,
        BaseScheduler
    )


@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_inherited_selection(
    mock_system,
    scheduler_class
):
    """
    Verify that cost-based schedulers reuse the common
    select_elevator() implementation.

    Individual schedulers should not duplicate
    eligibility checks or minimum-cost selection.
    """
    scheduler = scheduler_class()

    scheduler.set_system(mock_system)
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_implements_cost(
    mock_system,
    scheduler_class
):
    """
    Verify that each concrete cost-based scheduler
    implements its own cost() method.
    """
    scheduler = scheduler_class()

    scheduler.set_system(mock_system)
    assert (
        scheduler.cost.__func__
        is scheduler_class.cost
    )

    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


# ========================================================
# EstimatedTotalTimeScheduler multiple inheritance
# ========================================================

def test_total_time_scheduler_inheritance():
    """
    Verify that EstimatedTotalTimeScheduler inherits
    both waiting-time and travel-time estimation.

    Both parents share CostBasedScheduler.
    """
    assert issubclass(
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler
    )

    assert issubclass(
        EstimatedTotalTimeScheduler,
        EstimatedTravelTimeScheduler
    )

    assert issubclass(
        EstimatedTotalTimeScheduler,
        CostBasedScheduler
    )

    assert issubclass(
        EstimatedTotalTimeScheduler,
        BaseScheduler
    )


def test_total_time_scheduler_method_resolution_order():
    """
    Verify Python's method resolution order.

    CostBasedScheduler provides select_elevator().
    BaseScheduler provides initialization and reset().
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


def test_total_time_scheduler_inherited_methods(mock_system):
    """
    Verify that each method resolves to the correct class.

    Waiting-time methods come from EstimatedWaitTimeScheduler.

    Travel-time methods come from EstimatedTravelTimeScheduler.

    Total-time cost is implemented by
    EstimatedTotalTimeScheduler.

    Elevator selection comes from CostBasedScheduler.
    """
    scheduler = EstimatedTotalTimeScheduler()

    scheduler.set_system(mock_system)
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

    assert (
        scheduler.estimate_total_time.__func__
        is EstimatedTotalTimeScheduler.estimate_total_time
    )

    assert (
        scheduler.cost.__func__
        is EstimatedTotalTimeScheduler.cost
    )

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


# ========================================================
# Scheduler reset interface
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_has_reset(
    mock_system,
    name,
    expected_class
):
    """
    Every scheduler must expose a callable reset() method.

    Stateful schedulers override reset().
    Stateless schedulers inherit BaseScheduler.reset().
    """
    scheduler = get_scheduler(name)()
    scheduler.set_system(mock_system)
    assert isinstance(scheduler, expected_class)
    assert callable(scheduler.reset)

    scheduler.reset()


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_scheduler_reset_preserves_system(
    mock_system,
    name,
    expected_class
):
    """
    Reset must not replace the System reference.
    """
    scheduler = expected_class()
    scheduler.set_system(mock_system)
    original_system = scheduler.system

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system is mock_system


@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_stateless_scheduler_reset_is_noop(
    mock_system,
    scheduler_class
):
    """
    Stateless cost-based schedulers must preserve
    their configuration when reset is called.
    """
    scheduler = scheduler_class()
    scheduler.set_system(mock_system)
    original_state = scheduler.__dict__.copy()

    scheduler.reset()

    assert scheduler.__dict__ == original_state


def test_round_robin_reset_through_registry(mock_system):
    """
    Verify that RoundRobinScheduler.reset() restores
    its initial scheduling index.
    """
    scheduler_class = get_scheduler(
        "round_robin_scheduler"
    )

    scheduler = scheduler_class()

    scheduler.set_system(mock_system)
    scheduler.next_elevator = 2

    scheduler.reset()

    assert scheduler.next_elevator == 0


def test_least_recently_assigned_reset_through_registry(
    mock_system
):
    """
    Verify that LeastRecentlyAssignedScheduler.reset()
    clears the assignment counter and history.
    """
    scheduler_class = get_scheduler(
        "least_recently_assigned_scheduler"
    )

    scheduler = scheduler_class()

    scheduler.set_system(mock_system)
    scheduler.assignment_count = 10
    scheduler.last_assigned = {
        0: 5,
        1: 8,
        2: 9,
    }

    scheduler.reset()

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_reset_does_not_modify_elevators(mock_system):
    """
    Verify that scheduler reset does not reset or
    modify individual elevators.

    Elevator reset remains System's responsibility.
    """
    for _, scheduler_class in REGISTERED_SCHEDULERS:
        scheduler = scheduler_class()
        scheduler.set_system(mock_system)
        scheduler.reset()

    for elevator in mock_system.elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


# ========================================================
# get_schedulers: Multiple scheduler lookup
# ========================================================

def test_get_schedulers_empty_list():
    """
    An empty list of scheduler names must produce
    an empty list of classes.
    """
    assert get_schedulers([]) == []


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_schedulers_single_name(name, expected_class):
    """
    Verify that get_schedulers([name]) behaves exactly
    like get_scheduler(name), wrapped in a list.
    """
    assert get_schedulers([name]) == [expected_class]


def test_get_schedulers_all_registered_in_order():
    """
    Verify that all registered scheduler classes
    are returned in the same order as their names.
    """
    names = [
        name
        for name, _ in REGISTERED_SCHEDULERS
    ]

    expected = [
        scheduler_class
        for _, scheduler_class in REGISTERED_SCHEDULERS
    ]

    assert get_schedulers(names) == expected


def test_get_schedulers_preserves_reversed_order():
    """
    Verify that get_schedulers() does not sort
    the supplied scheduler names.
    """
    reversed_entries = list(reversed(REGISTERED_SCHEDULERS))

    names = [
        name
        for name, _ in reversed_entries
    ]

    expected = [
        scheduler_class
        for _, scheduler_class in reversed_entries
    ]

    assert get_schedulers(names) == expected


def test_get_schedulers_preserves_duplicates():
    """
    Verify that duplicate scheduler names produce
    duplicate references to the same class.

    The function must not deduplicate the input.
    """
    names = [
        "round_robin_scheduler",
        "estimated_wait_time_scheduler",
        "round_robin_scheduler",
    ]

    result = get_schedulers(names)

    assert result == [
        RoundRobinScheduler,
        EstimatedWaitTimeScheduler,
        RoundRobinScheduler,
    ]

    assert result[0] is result[2]


@pytest.mark.parametrize(
    "invalid_name",
    [
        "unknown",
        "",
        None,
        123,
    ]
)
def test_get_schedulers_unsupported_names_preserve_positions(
    invalid_name
):
    """
    Verify that unsupported names produce None entries
    without changing the positions of valid results.

    This matches get_scheduler() behavior.
    """
    names = [
        "round_robin_scheduler",
        invalid_name,
        "passenger_count_waiting_scheduler",
    ]

    result = get_schedulers(names)

    assert result == [
        RoundRobinScheduler,
        None,
        PassengerCountWaitingScheduler,
    ]


def test_get_schedulers_returns_classes_not_instances():
    """
    Verify that get_schedulers() returns scheduler
    classes rather than instantiated objects.
    """
    result = get_schedulers([
        "estimated_max_wait_time_scheduler",
        "passenger_count_onboard_scheduler",
    ])

    assert all(
        isinstance(scheduler_class, type)
        for scheduler_class in result
    )

    assert result == [
        EstimatedMaxWaitTimeScheduler,
        PassengerCountOnboardScheduler,
    ]


def test_get_schedulers_does_not_instantiate(monkeypatch):
    """
    Verify that get_schedulers() does not invoke
    scheduler constructors.

    Construction remains the caller's responsibility.
    """

    def fail_if_called(self):
        raise AssertionError(
            "Unexpected scheduler construction"
        )

    monkeypatch.setattr(
        RoundRobinScheduler,
        "__init__",
        fail_if_called
    )

    result = get_schedulers([
        "round_robin_scheduler"
    ])

    assert result == [RoundRobinScheduler]


def test_get_schedulers_matches_individual_lookup():
    """
    Verify that get_schedulers() is equivalent to
    applying get_scheduler() to each supplied name.
    """
    names = [
        "estimated_total_wait_time_scheduler",
        "missing_scheduler",
        "least_recently_assigned_scheduler",
    ]

    expected = [
        get_scheduler(name)
        for name in names
    ]

    assert get_schedulers(names) == expected


# ========================================================
# Additional registry consistency checks
# ========================================================

def test_registered_scheduler_names_are_unique():
    """
    Verify that no scheduler name appears twice
    in the expected registry definition.
    """
    names = [
        name
        for name, _ in REGISTERED_SCHEDULERS
    ]

    assert len(names) == len(set(names))


def test_registered_scheduler_classes_are_unique():
    """
    Verify that each registered name maps to
    a distinct scheduler implementation class.
    """
    classes = [
        scheduler_class
        for _, scheduler_class in REGISTERED_SCHEDULERS
    ]

    assert len(classes) == len(set(classes))


def test_all_registered_schedulers_are_concrete():
    """
    Verify that every registered scheduler can
    be instantiated.

    Abstract classes such as CostBasedScheduler
    should not appear in the registry.
    """
    for _, scheduler_class in REGISTERED_SCHEDULERS:
        assert not scheduler_class.__abstractmethods__


def test_cost_based_scheduler_not_registered():
    """
    Verify that the abstract CostBasedScheduler
    is not directly available through the registry.
    """
    assert get_scheduler("cost_based_scheduler") is None


def test_get_schedulers_does_not_modify_input():
    """
    Verify that get_schedulers() does not mutate
    the caller's list of scheduler names.
    """
    names = [
        "round_robin_scheduler",
        "estimated_wait_time_scheduler",
    ]

    original = names.copy()

    get_schedulers(names)

    assert names == original


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_starts_unattached(name, expected_class):
    """Registry classes construct without System and attach later."""
    scheduler = get_scheduler(name)()

    assert isinstance(scheduler, expected_class)
    assert scheduler.system is None


def test_registry_scheduler_attachment_rejects_second_system(mock_system):
    """A scheduler cannot be attached to a different System."""
    scheduler = get_scheduler("round_robin_scheduler")()
    scheduler.set_system(mock_system)

    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


# ========================================================
# PassengerCountTotalScheduler multiple inheritance
# ========================================================

def test_passenger_count_total_scheduler_inheritance():
    """
    Verify that PassengerCountTotalScheduler inherits
    from both passenger-count schedulers.
    """
    assert issubclass(
        PassengerCountTotalScheduler,
        PassengerCountOnboardScheduler
    )
    assert issubclass(
        PassengerCountTotalScheduler,
        PassengerCountWaitingScheduler
    )
    assert issubclass(
        PassengerCountTotalScheduler,
        CostBasedScheduler
    )
    assert issubclass(
        PassengerCountTotalScheduler,
        BaseScheduler
    )


def test_passenger_count_total_scheduler_method_resolution_order():
    """
    Verify that Python resolves the diamond inheritance
    hierarchy without duplicating shared base classes.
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


def test_passenger_count_total_scheduler_inherited_methods():
    """
    Verify that total passenger-count scheduling
    overrides cost() but inherits elevator selection.
    """
    scheduler = PassengerCountTotalScheduler()

    assert (
        scheduler.cost.__func__
        is PassengerCountTotalScheduler.cost
    )
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


@pytest.mark.parametrize(
    "scheduler_class",
    [
        PassengerCountOnboardScheduler,
        PassengerCountWaitingScheduler,
        PassengerCountTotalScheduler,
    ]
)
def test_passenger_count_scheduler_normalization_defaults_true(
    scheduler_class
):
    """
    All passenger-count schedulers should enable
    capacity normalization by default.
    """
    scheduler = scheduler_class()
    assert scheduler.normalize is True


@pytest.mark.parametrize(
    "scheduler_class",
    [
        PassengerCountOnboardScheduler,
        PassengerCountWaitingScheduler,
        PassengerCountTotalScheduler,
    ]
)
@pytest.mark.parametrize("normalize", [True, False])
def test_passenger_count_scheduler_accepts_normalization_flag(
    scheduler_class,
    normalize
):
    """
    Verify that each passenger-count scheduler accepts
    both normalization configurations.
    """
    scheduler = scheduler_class(normalize=normalize)
    assert scheduler.normalize is normalize


def test_get_schedulers_includes_passenger_count_total():
    """
    Verify that the multiple-lookup helper supports
    the new total passenger-count scheduler.
    """
    result = get_schedulers([
        "passenger_count_onboard_scheduler",
        "passenger_count_waiting_scheduler",
        "passenger_count_total_scheduler",
    ])

    assert result == [
        PassengerCountOnboardScheduler,
        PassengerCountWaitingScheduler,
        PassengerCountTotalScheduler,
    ]
