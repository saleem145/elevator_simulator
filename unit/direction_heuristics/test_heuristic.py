
import pytest

from src.direction_heuristics.heuristic import get_heuristic
from src.direction_heuristics.nearest_request_heuristic import (
    NearestRequestHeuristic
)
from src.direction_heuristics.longest_waiting_passenger_heuristic import (
    LongestWaitingPassengerHeuristic
)
from src.direction_heuristics.base_direction_heuristic import (
    BaseDirectionHeuristic
)


# --------------------------------------------------------
# Registered heuristics
# --------------------------------------------------------

# Define the expected registry mappings.
#
# Each entry contains:
#   - The string used to identify the heuristic.
#   - The corresponding heuristic implementation class.
#
# Parameterizing tests with this list ensures that every
# registered heuristic is tested consistently.
#
# When adding another heuristic in the future, add its
# name and class here to include it in all registry tests.

REGISTERED_HEURISTICS = [
    (
        "nearest_request_heuristic",
        NearestRequestHeuristic
    ),
    (
        "longest_waiting_passenger_heuristic",
        LongestWaitingPassengerHeuristic
    ),
]


# --------------------------------------------------------
# Valid heuristic lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name,expected_class",
    REGISTERED_HEURISTICS
)
def test_get_valid_heuristic(heuristic_name, expected_class):
    """
    Verify that get_heuristic() returns the correct class
    for every registered heuristic name.

    The function must return the class itself rather
    than constructing a heuristic instance.

    Also verify that the returned class inherits from
    the abstract direction heuristic interface.
    """

    heuristic_class = get_heuristic(heuristic_name)

    # Verify that the registry returns exactly the
    # expected heuristic implementation.
    assert heuristic_class is expected_class

    # Verify that the returned class implements
    # the abstract heuristic interface.
    assert issubclass(
        heuristic_class,
        BaseDirectionHeuristic
    )


# --------------------------------------------------------
# Invalid heuristic lookup
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name",
    [
        "invalid_heuristic",
        "directional_persistence_heuristic",
        "nearest_request",
        "longest_waiting_passenger",
        "NearestRequestHeuristic",
        "LongestWaitingPassengerHeuristic",
        "",
        None,
        123,
    ]
)
def test_get_invalid_heuristic(heuristic_name):
    """
    Verify that get_heuristic() returns None for
    unsupported heuristic names.

    The registry recognizes only exact names defined
    in REGISTERED_HEURISTICS.

    Unsupported names, class names, empty strings,
    and non-string values must return None.
    """

    heuristic_class = get_heuristic(heuristic_name)

    assert heuristic_class is None


# --------------------------------------------------------
# Exact name matching
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name",
    [
        "NEAREST_REQUEST_HEURISTIC",
        "Nearest_Request_Heuristic",
        "nearest_request_heuristic ",
        " nearest_request_heuristic",
        "nearest-request-heuristic",

        "LONGEST_WAITING_PASSENGER_HEURISTIC",
        "Longest_Waiting_Passenger_Heuristic",
        "longest_waiting_passenger_heuristic ",
        " longest_waiting_passenger_heuristic",
        "longest-waiting-passenger-heuristic",
    ]
)
def test_heuristic_name_is_exact(heuristic_name):
    """
    Verify that heuristic names require an exact match.

    The registry does not normalize:
      - Capitalization.
      - Leading or trailing whitespace.
      - Underscores versus hyphens.

    This test documents the current registry behavior
    for both heuristic implementations.
    """

    assert get_heuristic(heuristic_name) is None


# --------------------------------------------------------
# Heuristic class versus instance
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name,expected_class",
    REGISTERED_HEURISTICS
)
def test_get_heuristic_returns_class(
    heuristic_name,
    expected_class
):
    """
    Verify that get_heuristic() returns a class,
    not an initialized heuristic object.

    Elevator is responsible for constructing the
    heuristic and passing itself to the constructor.
    """

    heuristic_class = get_heuristic(heuristic_name)

    # The returned object must be a Python class.
    assert isinstance(heuristic_class, type)

    # It must be the exact registered class.
    assert heuristic_class is expected_class


# --------------------------------------------------------
# Heuristic construction
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name,expected_class",
    REGISTERED_HEURISTICS
)
def test_returned_heuristic_can_be_instantiated(
    heuristic_name,
    expected_class
):
    """
    Verify that each registered heuristic class can
    be instantiated with an elevator object.

    A simple object is sufficient because the heuristic
    constructors only store the elevator reference.

    Actual direction computation is tested separately
    in the corresponding heuristic unit tests.
    """

    # Placeholder elevator object.
    elevator = object()

    # Resolve the heuristic class through the registry.
    heuristic_class = get_heuristic(heuristic_name)

    # Construct the heuristic.
    heuristic = heuristic_class(elevator)

    # Verify the correct implementation was constructed.
    assert isinstance(
        heuristic,
        expected_class
    )

    # Verify that the original elevator reference is stored.
    assert heuristic.elevator is elevator


# --------------------------------------------------------
# Registry lookup consistency
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name,expected_class",
    REGISTERED_HEURISTICS
)
def test_repeated_heuristic_lookup(
    heuristic_name,
    expected_class
):
    """
    Verify that repeated lookups return the same
    heuristic class object.

    The registry must not construct a new class
    or heuristic instance for each lookup.
    """

    first = get_heuristic(heuristic_name)
    second = get_heuristic(heuristic_name)

    assert first is second
    assert first is expected_class


# --------------------------------------------------------
# Registry does not instantiate heuristics
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic_name,expected_class",
    REGISTERED_HEURISTICS
)
def test_get_heuristic_does_not_create_instance(
    monkeypatch,
    heuristic_name,
    expected_class
):
    """
    Verify that get_heuristic() only returns the
    registered class without invoking its constructor.

    Temporarily replace the heuristic constructor with
    a function that raises an exception if called.

    A successful lookup proves that the registry
    does not instantiate the heuristic.

    This test applies to both registered heuristics.
    """

    def fail_if_called(self, elevator):
        raise AssertionError(
            "Heuristic constructor should not be called"
        )

    # Replace the constructor temporarily.
    monkeypatch.setattr(
        expected_class,
        "__init__",
        fail_if_called
    )

    # Lookup should return the class without invoking __init__().
    heuristic_class = get_heuristic(heuristic_name)

    assert heuristic_class is expected_class
