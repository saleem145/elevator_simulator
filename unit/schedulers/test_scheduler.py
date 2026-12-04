import pytest

from src.schedulers import get_scheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.base_scheduler import BaseScheduler


# --------------------------------------------------------
# Valid scheduler lookup
# --------------------------------------------------------

def test_get_round_robin_scheduler():
    """
    Verify that get_scheduler() returns the correct class
    when given the registered round-robin scheduler name.

    The function should return the class itself, rather
    than constructing a scheduler instance.
    """

    scheduler_class = get_scheduler("round_robin_scheduler")

    # Verify that the returned class is exactly
    # the registered RoundRobinScheduler class.
    assert scheduler_class is RoundRobinScheduler

    # Verify that the returned class inherits from
    # the abstract scheduler interface.
    assert issubclass(scheduler_class, BaseScheduler)


# --------------------------------------------------------
# Invalid scheduler lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name",
    [
        "invalid_scheduler",
        "nearest_elevator_scheduler",
        "round_robin",
        "RoundRobinScheduler",
        "",
        None,
        123,
    ]
)
def test_get_invalid_scheduler(scheduler_name):
    """
    Verify that get_scheduler() returns None for
    unsupported scheduler names.

    The registry currently recognizes only the exact
    string "round_robin_scheduler".

    Unsupported names, incorrect capitalization,
    empty strings, and non-string values should
    all return None.
    """

    scheduler_class = get_scheduler(scheduler_name)

    assert scheduler_class is None


# --------------------------------------------------------
# Exact name matching
# --------------------------------------------------------

@pytest.mark.parametrize(
    "scheduler_name",
    [
        "ROUND_ROBIN_SCHEDULER",
        "Round_Robin_Scheduler",
        "round_robin_scheduler ",
        " round_robin_scheduler",
        "round-robin-scheduler",
    ]
)
def test_scheduler_name_is_exact(scheduler_name):
    """
    Verify that scheduler names require an exact match.

    The registry does not normalize capitalization,
    whitespace, or separators.

    This test documents the current behavior.
    """

    assert get_scheduler(scheduler_name) is None


# --------------------------------------------------------
# Scheduler class versus instance
# --------------------------------------------------------

def test_get_scheduler_returns_class():
    """
    Verify that get_scheduler() returns a scheduler class,
    not an initialized scheduler object.

    System is responsible for constructing the scheduler
    and passing it the elevator collection.
    """

    scheduler_class = get_scheduler("round_robin_scheduler")

    assert isinstance(scheduler_class, type)

    assert scheduler_class is RoundRobinScheduler


# --------------------------------------------------------
# Scheduler construction
# --------------------------------------------------------

def test_returned_scheduler_can_be_instantiated():
    """
    Verify that the class returned by get_scheduler()
    can be instantiated with an elevator collection.

    Mocked elevators are unnecessary here because
    the scheduler constructor only stores the collection.
    """

    elevators = [object(), object(), object()]

    scheduler_class = get_scheduler("round_robin_scheduler")

    scheduler = scheduler_class(elevators)

    # Verify that the scheduler was initialized correctly.
    assert isinstance(scheduler, RoundRobinScheduler)

    # Verify that the original elevator collection is stored.
    assert scheduler.elevators is elevators

    # Verify that round-robin scheduling starts at index zero.
    assert scheduler.next_elevator == 0


# --------------------------------------------------------
# Registry lookup consistency
# --------------------------------------------------------

def test_repeated_scheduler_lookup():
    """
    Verify that repeated lookups return the same
    scheduler class object.

    The registry should not construct a new class
    or scheduler instance for each lookup.
    """

    first = get_scheduler("round_robin_scheduler")
    second = get_scheduler("round_robin_scheduler")

    assert first is second
    assert first is RoundRobinScheduler


# --------------------------------------------------------
# Registry does not instantiate schedulers
# --------------------------------------------------------

def test_get_scheduler_does_not_create_instance(monkeypatch):
    """
    Verify that get_scheduler() only returns the class
    without invoking its constructor.

    Replace RoundRobinScheduler.__init__ temporarily
    with a function that raises an exception if called.

    A successful lookup demonstrates that the registry
    does not instantiate the scheduler.
    """

    def fail_if_called(self, elevators):
        raise AssertionError(
            "Scheduler constructor should not be called"
        )

    monkeypatch.setattr(
        RoundRobinScheduler,
        "__init__",
        fail_if_called
    )

    # Retrieving the class must not invoke __init__().
    scheduler_class = get_scheduler("round_robin_scheduler")

    assert scheduler_class is RoundRobinScheduler
