from abc import ABC
from unittest.mock import Mock

import pytest

from src.schedulers import get_scheduler
from src.schedulers.base_scheduler import BaseScheduler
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

# Define the expected registry mappings.
#
# Each entry contains:
#   - The string identifying the scheduling algorithm.
#   - The corresponding scheduler implementation class.
#
# Using a shared list allows the same tests to run
# against every registered scheduler.
#
# When additional schedulers are implemented, add
# their names and classes here.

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

    All scheduler constructors receive a System instance
    rather than a list of elevators.

    Actual Elevator objects are unnecessary because
    these tests focus on registry lookup and scheduler
    initialization.

    LeastRecentlyAssignedScheduler additionally inspects
    system.elevators to initialize its assignment history.

    The other schedulers retain the System reference
    through BaseScheduler.
    """

    system = Mock()

    # Create three mock elevators with unique IDs.
    elevators = []

    for i in range(3):

        elevator = Mock()
        elevator.id = i

        elevators.append(elevator)

    # Store the elevator collection on System.
    system.elevators = elevators

    # By default, all elevators are eligible.
    system.eligible_elevators.return_value = elevators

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

    The registry must return the class itself rather
    than constructing a scheduler instance.

    Also verify that every scheduler inherits from
    the abstract BaseScheduler interface.
    """

    scheduler_class = get_scheduler(scheduler_name)

    # Verify exact registry mapping.
    assert scheduler_class is expected_class

    # Verify inheritance from BaseScheduler.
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

    The registry recognizes only the exact strings
    defined in REGISTERED_SCHEDULERS.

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
    Verify that scheduler names require an exact match.

    The registry does not normalize:
      - Capitalization.
      - Leading or trailing whitespace.
      - Underscores versus hyphens.

    This test documents the current behavior for
    all five registered scheduling algorithms.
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
    Verify that get_scheduler() returns a scheduler
    class rather than an initialized scheduler object.

    System is responsible for constructing the
    scheduler and passing itself to the constructor.
    """

    scheduler_class = get_scheduler(scheduler_name)

    # The returned object must be a Python class.
    assert isinstance(scheduler_class, type)

    # Verify exact class identity.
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

    The scheduler must retain the original System
    reference rather than the elevator collection.

    Scheduling behavior is tested separately in
    each scheduler's dedicated unit test file.
    """

    # Retrieve scheduler class from registry.
    scheduler_class = get_scheduler(scheduler_name)

    # Construct scheduler with System.
    scheduler = scheduler_class(mock_system)

    # Verify the correct implementation was constructed.
    assert isinstance(
        scheduler,
        expected_class
    )

    # Verify the original System reference is retained.
    assert scheduler.system is mock_system

    # Verify that the constructed scheduler implements
    # the abstract scheduler interface.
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

    This behavior is specific to round-robin scheduling.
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

    The counter distinguishes assignments occurring
    during the same simulation time step.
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

    Assignment history is indexed by elevator ID.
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
    Verify that assignment history is initialized
    correctly for a single-elevator System.
    """

    system = Mock()

    elevator = Mock()
    elevator.id = 0

    system.elevators = [elevator]

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {0: -1}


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

    Both parent classes ultimately inherit BaseScheduler.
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
      4. BaseScheduler
      5. ABC
      6. object

    BaseScheduler inherits from ABC, which introduces
    an additional class into the method resolution order.

    This ensures that:
      - Waiting-time estimation comes from
        EstimatedWaitTimeScheduler.
      - Travel-time estimation comes from
        EstimatedTravelTimeScheduler.
      - Both parent classes share BaseScheduler.
    """

    assert EstimatedTotalTimeScheduler.__mro__ == (
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_total_time_scheduler_inherited_methods(mock_system):
    """
    Verify that EstimatedTotalTimeScheduler inherits
    the correct estimation methods.

    Waiting-time estimation comes from
    EstimatedWaitTimeScheduler.

    Travel-time estimation comes from
    EstimatedTravelTimeScheduler.

    The total-time scheduler implements its own
    estimate_total_time() and select_elevator().
    """

    scheduler = EstimatedTotalTimeScheduler(mock_system)

    # Waiting-time estimation.
    assert (
        scheduler.estimate_wait_time.__func__
        is EstimatedWaitTimeScheduler.estimate_wait_time
    )

    # Sweep endpoint estimation.
    assert (
        scheduler.get_sweep_endpoint.__func__
        is EstimatedWaitTimeScheduler.get_sweep_endpoint
    )

    # Travel-time estimation.
    assert (
        scheduler.estimate_travel_time.__func__
        is EstimatedTravelTimeScheduler.estimate_travel_time
    )

    # Intermediate-stop estimation.
    assert (
        scheduler.estimate_stops.__func__
        is EstimatedTravelTimeScheduler.estimate_stops
    )

    # Total-time estimation belongs to the new scheduler.
    assert (
        scheduler.estimate_total_time.__func__
        is EstimatedTotalTimeScheduler.estimate_total_time
    )

    # Elevator selection belongs to the new scheduler.
    assert (
        scheduler.select_elevator.__func__
        is EstimatedTotalTimeScheduler.select_elevator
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
    Verify that get_scheduler() only returns the
    registered scheduler class without invoking
    its constructor.

    Temporarily replace the scheduler constructor
    with a function that raises an exception if called.

    A successful lookup demonstrates that the registry
    does not instantiate the scheduler.

    This test applies to all five registered schedulers.
    """

    def fail_if_called(self, system):
        raise AssertionError(
            "Scheduler constructor should not be called"
        )

    # Temporarily replace the constructor.
    monkeypatch.setattr(
        expected_class,
        "__init__",
        fail_if_called
    )

    # Registry lookup must not invoke __init__().
    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is expected_class
