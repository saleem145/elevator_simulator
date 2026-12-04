import pytest

from src.schedulers import get_scheduler
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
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
]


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
        "RoundRobinScheduler",
        "EstimatedWaitTimeScheduler",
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
    for both registered scheduling algorithms.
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
    scheduler and passing it the elevator collection.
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
    scheduler_name,
    expected_class
):
    """
    Verify that each registered scheduler can be
    instantiated with an elevator collection.

    Actual Elevator objects are unnecessary because
    both scheduler constructors only store the
    elevator collection.

    Scheduling behavior is tested separately in
    the corresponding scheduler unit tests.
    """

    # Create placeholder elevator objects.
    elevators = [
        object(),
        object(),
        object()
    ]

    # Retrieve the scheduler class from the registry.
    scheduler_class = get_scheduler(scheduler_name)

    # Construct the scheduler.
    scheduler = scheduler_class(elevators)

    # Verify the correct implementation was constructed.
    assert isinstance(
        scheduler,
        expected_class
    )

    # Verify that the original elevator collection is stored.
    assert scheduler.elevators is elevators


# --------------------------------------------------------
# Round-robin-specific initialization
# --------------------------------------------------------

def test_round_robin_initial_index():
    """
    Verify that RoundRobinScheduler initializes its
    next_elevator index to zero.

    This behavior is specific to round-robin scheduling.
    EstimatedWaitTimeScheduler does not maintain
    a round-robin index.
    """

    elevators = [object(), object()]

    scheduler_class = get_scheduler("round_robin_scheduler")

    scheduler = scheduler_class(elevators)

    assert scheduler.next_elevator == 0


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

    This test applies to both registered schedulers.
    """

    def fail_if_called(self, elevators):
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
