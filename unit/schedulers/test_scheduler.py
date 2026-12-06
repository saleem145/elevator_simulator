from abc import ABC
from unittest.mock import Mock

import pytest

from src.schedulers import get_scheduler
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)
from src.schedulers.estimated_total_time_scheduler import (
    EstimatedTotalTimeScheduler
)
from src.schedulers.least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler
)


# --------------------------------------------------------
# Registered schedulers
# --------------------------------------------------------

# Each entry contains:
#   - The registered scheduler name.
#   - The corresponding implementation class.
#
# CostBasedScheduler is abstract and is not registered
# directly. Only concrete schedulers are registered.

REGISTERED_SCHEDULERS = [
    (
        "round_robin_scheduler",
        RoundRobinScheduler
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
        "least_recently_assigned_scheduler",
        LeastRecentlyAssignedScheduler
    ),
]


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def mock_system():
    """
    Create a mocked System containing three elevators.

    All scheduler constructors receive a System instance.

    Actual Elevator objects are unnecessary because these
    tests focus on registry lookup, scheduler construction,
    inheritance, and method resolution.

    LeastRecentlyAssignedScheduler inspects elevator IDs
    to initialize its assignment history.

    Cost-based schedulers retain the System reference
    through BaseScheduler.
    """

    system = Mock()

    elevators = []

    for i in range(3):
        elevator = Mock()
        elevator.id = i
        elevators.append(elevator)

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    system.current_time = 0

    return system


# --------------------------------------------------------
# Valid scheduler lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_valid_scheduler(
    scheduler_name,
    expected_class
):
    """
    Verify that get_scheduler() returns the correct class
    for every registered scheduler name.

    The registry returns the class itself rather than
    constructing an instance.

    Every registered scheduler must inherit BaseScheduler.
    """

    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is expected_class

    assert issubclass(
        scheduler_class,
        BaseScheduler
    )


# --------------------------------------------------------
# Invalid scheduler lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name",
    [
        "invalid_scheduler",
        "nearest_elevator_scheduler",
        "round_robin",
        "estimated_wait_time",
        "estimated_travel_time",
        "estimated_total_time",
        "least_recently_assigned",
        "cost_based_scheduler",
        "CostBasedScheduler",
        "RoundRobinScheduler",
        "EstimatedWaitTimeScheduler",
        "EstimatedTravelTimeScheduler",
        "EstimatedTotalTimeScheduler",
        "LeastRecentlyAssignedScheduler",
        "",
        None,
        123,
    ]
)
def test_get_invalid_scheduler(scheduler_name):
    """
    Verify that get_scheduler() returns None for
    unsupported scheduler names.

    Abstract scheduler classes are not registered.

    Unsupported names, class names, empty strings,
    and non-string values must return None.
    """

    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is None


# --------------------------------------------------------
# Exact name matching
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name",
    [
        # Invalid round-robin names.
        "ROUND_ROBIN_SCHEDULER",
        "Round_Robin_Scheduler",
        "round_robin_scheduler ",
        " round_robin_scheduler",
        "round-robin-scheduler",

        # Invalid estimated-wait-time names.
        "ESTIMATED_WAIT_TIME_SCHEDULER",
        "Estimated_Wait_Time_Scheduler",
        "estimated_wait_time_scheduler ",
        " estimated_wait_time_scheduler",
        "estimated-wait-time-scheduler",

        # Invalid estimated-travel-time names.
        "ESTIMATED_TRAVEL_TIME_SCHEDULER",
        "Estimated_Travel_Time_Scheduler",
        "estimated_travel_time_scheduler ",
        " estimated_travel_time_scheduler",
        "estimated-travel-time-scheduler",

        # Invalid estimated-total-time names.
        "ESTIMATED_TOTAL_TIME_SCHEDULER",
        "Estimated_Total_Time_Scheduler",
        "estimated_total_time_scheduler ",
        " estimated_total_time_scheduler",
        "estimated-total-time-scheduler",

        # Invalid least-recently-assigned names.
        "LEAST_RECENTLY_ASSIGNED_SCHEDULER",
        "Least_Recently_Assigned_Scheduler",
        "least_recently_assigned_scheduler ",
        " least_recently_assigned_scheduler",
        "least-recently-assigned-scheduler",
    ]
)
def test_scheduler_name_is_exact(scheduler_name):
    """
    Verify that scheduler names require exact matching.

    The registry does not normalize:
      - Capitalization.
      - Leading or trailing whitespace.
      - Underscores versus hyphens.
    """

    assert get_scheduler(scheduler_name) is None


# --------------------------------------------------------
# Scheduler class versus instance
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_returns_class(
    scheduler_name,
    expected_class
):
    """
    Verify that get_scheduler() returns a class rather
    than an initialized scheduler object.

    System is responsible for constructing the scheduler
    and passing itself to the constructor.
    """

    scheduler_class = get_scheduler(scheduler_name)

    assert isinstance(scheduler_class, type)

    assert scheduler_class is expected_class


# --------------------------------------------------------
# Scheduler construction
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_returned_scheduler_can_be_instantiated(
    mock_system,
    scheduler_name,
    expected_class
):
    """
    Verify that every registered scheduler can be
    instantiated with a System instance.

    The scheduler must retain the original System reference.

    Scheduling behavior is tested separately in each
    scheduler's dedicated unit test file.
    """

    scheduler_class = get_scheduler(scheduler_name)

    scheduler = scheduler_class(mock_system)

    assert isinstance(
        scheduler,
        expected_class
    )

    assert scheduler.system is mock_system

    assert isinstance(
        scheduler,
        BaseScheduler
    )


# --------------------------------------------------------
# Round-robin-specific initialization
# --------------------------------------------------------

def test_round_robin_initial_index(mock_system):
    """
    Verify that RoundRobinScheduler initializes its
    next_elevator index to zero.
    """

    scheduler_class = get_scheduler(
        "round_robin_scheduler"
    )

    scheduler = scheduler_class(mock_system)

    assert scheduler.next_elevator == 0

    assert scheduler.system is mock_system


# --------------------------------------------------------
# Least-recently-assigned initialization
# --------------------------------------------------------

def test_least_recently_assigned_initial_counter(mock_system):
    """
    Verify that LeastRecentlyAssignedScheduler initializes
    its assignment counter to zero.
    """

    scheduler_class = get_scheduler(
        "least_recently_assigned_scheduler"
    )

    scheduler = scheduler_class(mock_system)

    assert scheduler.assignment_count == 0


def test_least_recently_assigned_initial_history(mock_system):
    """
    Verify that every elevator initially has an
    assignment sequence number of -1.

    A value of -1 indicates that the elevator has
    never received a passenger assignment.
    """

    scheduler_class = get_scheduler(
        "least_recently_assigned_scheduler"
    )

    scheduler = scheduler_class(mock_system)

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1
    }

    assert scheduler.system is mock_system


def test_least_recently_assigned_single_elevator():
    """
    Verify assignment-history initialization for
    a single-elevator System.
    """

    system = Mock()

    elevator = Mock()
    elevator.id = 0

    system.elevators = [elevator]

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {0: -1}


# --------------------------------------------------------
# Cost-based scheduler inheritance
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_class",
    [
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        EstimatedTotalTimeScheduler,
    ]
)
def test_cost_based_scheduler_inheritance(scheduler_class):
    """
    Verify that all three estimation schedulers inherit
    from CostBasedScheduler.

    CostBasedScheduler provides the shared elevator
    selection algorithm.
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
    [
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        EstimatedTotalTimeScheduler,
    ]
)
def test_cost_based_scheduler_inherited_selection(
    mock_system,
    scheduler_class
):
    """
    Verify that cost-based schedulers inherit
    select_elevator() from CostBasedScheduler.

    Concrete schedulers should not duplicate the
    minimum-cost selection algorithm.
    """

    scheduler = scheduler_class(mock_system)

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


@pytest.mark.parametrize(
    "scheduler_class",
    [
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        EstimatedTotalTimeScheduler,
    ]
)
def test_cost_based_scheduler_implements_cost(
    mock_system,
    scheduler_class
):
    """
    Verify that each concrete cost-based scheduler
    implements its own cost() method.

    The implementation must belong to the concrete
    scheduler rather than CostBasedScheduler.
    """

    scheduler = scheduler_class(mock_system)

    assert (
        scheduler.cost.__func__
        is scheduler_class.cost
    )

    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


# --------------------------------------------------------
# Estimated-total-time inheritance
# --------------------------------------------------------

def test_total_time_scheduler_inheritance():
    """
    Verify that EstimatedTotalTimeScheduler inherits
    from both estimation schedulers.

    This allows it to reuse:
      - estimate_wait_time()
      - estimate_travel_time()

    Both estimation schedulers inherit CostBasedScheduler,
    which ultimately inherits BaseScheduler.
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
    Verify the method resolution order used by
    EstimatedTotalTimeScheduler.

    Python searches for methods in this order:

      1. EstimatedTotalTimeScheduler
      2. EstimatedWaitTimeScheduler
      3. EstimatedTravelTimeScheduler
      4. CostBasedScheduler
      5. BaseScheduler
      6. ABC
      7. object

    CostBasedScheduler provides the common elevator
    selection algorithm.

    EstimatedTotalTimeScheduler overrides cost() to
    combine waiting and travel time.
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
    Verify that EstimatedTotalTimeScheduler inherits
    the correct estimation and selection methods.

    Waiting-time estimation comes from
    EstimatedWaitTimeScheduler.

    Travel-time estimation comes from
    EstimatedTravelTimeScheduler.

    Elevator selection comes from CostBasedScheduler.

    EstimatedTotalTimeScheduler implements its own
    cost() and estimate_total_time() methods.
    """

    scheduler = EstimatedTotalTimeScheduler(mock_system)

    # ----------------------------------------------------
    # Waiting-time estimation
    # ----------------------------------------------------

    assert (
        scheduler.estimate_wait_time.__func__
        is EstimatedWaitTimeScheduler.estimate_wait_time
    )

    # ----------------------------------------------------
    # Sweep endpoint estimation
    # ----------------------------------------------------

    assert (
        scheduler.get_sweep_endpoint.__func__
        is EstimatedWaitTimeScheduler.get_sweep_endpoint
    )

    # ----------------------------------------------------
    # Travel-time estimation
    # ----------------------------------------------------

    assert (
        scheduler.estimate_travel_time.__func__
        is EstimatedTravelTimeScheduler.estimate_travel_time
    )

    # ----------------------------------------------------
    # Intermediate-stop estimation
    # ----------------------------------------------------

    assert (
        scheduler.estimate_stops.__func__
        is EstimatedTravelTimeScheduler.estimate_stops
    )

    # ----------------------------------------------------
    # Total-time estimation
    # ----------------------------------------------------

    assert (
        scheduler.estimate_total_time.__func__
        is EstimatedTotalTimeScheduler.estimate_total_time
    )

    # ----------------------------------------------------
    # Cost function
    # ----------------------------------------------------

    assert (
        scheduler.cost.__func__
        is EstimatedTotalTimeScheduler.cost
    )

    # ----------------------------------------------------
    # Elevator selection
    # ----------------------------------------------------

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


# --------------------------------------------------------
# Registry lookup consistency
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_repeated_scheduler_lookup(
    scheduler_name,
    expected_class
):
    """
    Verify that repeated lookups return the same
    scheduler class object.

    The registry must not construct a new class
    or scheduler instance for each lookup.
    """

    first = get_scheduler(scheduler_name)
    second = get_scheduler(scheduler_name)

    assert first is second
    assert first is expected_class


# --------------------------------------------------------
# Registry does not instantiate schedulers
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_does_not_create_instance(
    monkeypatch,
    scheduler_name,
    expected_class
):
    """
    Verify that get_scheduler() returns the registered
    scheduler class without invoking its constructor.

    Temporarily replace the scheduler constructor
    with a function that raises an exception if called.

    A successful lookup demonstrates that the registry
    does not instantiate the scheduler.
    """

    def fail_if_called(self, system):
        raise AssertionError(
            "Scheduler constructor should not be called"
        )

    monkeypatch.setattr(
        expected_class,
        "__init__",
        fail_if_called
    )

    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is expected_class


# --------------------------------------------------------
# Scheduler reset interface
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_has_reset(
    mock_system,
    scheduler_name,
    expected_class
):
    """
    Verify that every registered scheduler exposes
    the reset() interface.

    Stateful schedulers implement their own reset().
    Stateless schedulers inherit the default no-op
    implementation from BaseScheduler.
    """

    scheduler_class = get_scheduler(scheduler_name)

    scheduler = scheduler_class(mock_system)

    assert isinstance(scheduler, expected_class)

    assert hasattr(scheduler, "reset")
    assert callable(scheduler.reset)

    scheduler.reset()


@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_scheduler_reset_preserves_system(
    mock_system,
    scheduler_name,
    expected_class
):
    """
    Verify that resetting a scheduler does not replace
    its System reference.
    """

    scheduler = expected_class(mock_system)

    original_system = scheduler.system

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system is mock_system


@pytest.mark.parametrize(
    "scheduler_class",
    [
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        EstimatedTotalTimeScheduler,
    ]
)
def test_stateless_scheduler_reset_is_noop(
    mock_system,
    scheduler_class
):
    """
    Verify that stateless estimation schedulers can
    be reset without changing their configuration.

    These schedulers do not maintain assignment
    counters or round-robin indices.
    """

    scheduler = scheduler_class(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.reset()

    assert scheduler.__dict__ == original_state


def test_round_robin_reset_through_registry(mock_system):
    """
    Verify that RoundRobinScheduler.reset() restores
    its initial assignment index.
    """

    scheduler_class = get_scheduler(
        "round_robin_scheduler"
    )

    scheduler = scheduler_class(mock_system)

    scheduler.next_elevator = 2

    scheduler.reset()

    assert scheduler.next_elevator == 0


def test_least_recently_assigned_reset_through_registry(
    mock_system
):
    """
    Verify that LeastRecentlyAssignedScheduler.reset()
    clears its assignment history and counter.
    """

    scheduler_class = get_scheduler(
        "least_recently_assigned_scheduler"
    )

    scheduler = scheduler_class(mock_system)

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
    Verify that scheduler reset does not modify
    individual elevator objects.

    Elevator reset is handled separately by System.
    """

    for scheduler_name, scheduler_class in REGISTERED_SCHEDULERS:

        scheduler = scheduler_class(mock_system)

        scheduler.reset()

    for elevator in mock_system.elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()
