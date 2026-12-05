from unittest.mock import Mock

import pytest

from src.schedulers import get_scheduler
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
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
# Using a shared list allows us to run the same tests
# against every registered scheduler.
#
# When additional schedulers are implemented, add their
# names and classes here.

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

    The scheduler constructors now receive a System
    instance rather than a list of elevators.

    Actual Elevator objects are unnecessary because
    the scheduler constructors only need to retain
    the System reference.

    LeastRecentlyAssignedScheduler additionally
    inspects system.elevators to initialize its
    assignment history.
    """

    system = Mock()

    # Create three mock elevators with unique IDs.
    elevators = []

    for i in range(3):
        elevator = Mock()
        elevator.id = i
        elevators.append(elevator)

    # Store the elevator collection on the mock System.
    system.elevators = elevators

    return system


# --------------------------------------------------------
# Valid scheduler lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_valid_scheduler(scheduler_name, expected_class):
    """
    Verify that get_scheduler() returns the correct class
    for every registered scheduler name.

    The registry should return the class itself rather
    than constructing a scheduler instance.

    Also verify that the returned class inherits from
    the abstract BaseScheduler interface.
    """

    scheduler_class = get_scheduler(scheduler_name)

    # Verify that the registry returns the exact
    # expected scheduler implementation.
    assert scheduler_class is expected_class

    # Verify that the scheduler implements the
    # abstract scheduler interface.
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
        "least_recently_assigned",
        "RoundRobinScheduler",
        "EstimatedWaitTimeScheduler",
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
    and non-string values should return None.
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

    This test documents the current behavior
    for all registered scheduling algorithms.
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

    # Verify that it is exactly the expected class.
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
    Verify that each registered scheduler can be
    instantiated with a System instance.

    The scheduler should retain the original System
    reference rather than the elevator collection.

    Scheduling behavior is tested separately in
    the corresponding scheduler unit tests.
    """

    # Retrieve the scheduler class from the registry.
    scheduler_class = get_scheduler(scheduler_name)

    # Construct the scheduler with System.
    scheduler = scheduler_class(mock_system)

    # Verify the correct implementation was constructed.
    assert isinstance(
        scheduler,
        expected_class
    )

    # Verify that the original System reference is stored.
    assert scheduler.system is mock_system


# --------------------------------------------------------
# Round-robin-specific initialization
# --------------------------------------------------------

def test_round_robin_initial_index(mock_system):
    """
    Verify that RoundRobinScheduler initializes its
    next_elevator index to zero.

    This behavior is specific to round-robin scheduling.
    """

    scheduler_class = get_scheduler("round_robin_scheduler")

    scheduler = scheduler_class(mock_system)

    assert scheduler.next_elevator == 0

    # Verify that the scheduler retains System.
    assert scheduler.system is mock_system


# --------------------------------------------------------
# Least-recently-assigned initialization
# --------------------------------------------------------

def test_least_recently_assigned_initial_counter(mock_system):
    """
    Verify that LeastRecentlyAssignedScheduler initializes
    its assignment counter to zero.

    The counter is incremented after each passenger
    assignment, allowing assignments occurring during
    the same simulation time step to be distinguished.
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

    The dictionary is indexed by elevator ID.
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

    # Verify that the scheduler retains System.
    assert scheduler.system is mock_system


def test_least_recently_assigned_single_elevator():
    """
    Verify that assignment history is initialized
    correctly when System contains only one elevator.
    """

    system = Mock()

    elevator = Mock()
    elevator.id = 0

    system.elevators = [elevator]

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {0: -1}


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

    The registry should not construct a new class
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
    registered class without invoking its constructor.

    Temporarily replace the scheduler constructor
    with a function that raises an exception if called.

    A successful lookup demonstrates that the registry
    does not instantiate the scheduler.

    This test applies to all three registered schedulers.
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

    # Retrieving the class must not invoke __init__().
    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is expected_class
