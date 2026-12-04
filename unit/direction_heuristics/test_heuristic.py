import pytest

from src.direction_heuristics.heuristic import get_heuristic
from src.direction_heuristics.nearest_request_heuristic import (
    NearestRequestHeuristic
)
from src.direction_heuristics.base_direction_heuristic import (
    BaseDirectionHeuristic
)


# --------------------------------------------------------
# Valid heuristic lookup
# --------------------------------------------------------

def test_get_nearest_request_heuristic():
    """
    Verify that get_heuristic() returns the correct class
    when given the registered nearest-request heuristic name.

    The function should return the class itself, rather
    than constructing a heuristic instance.
    """

    heuristic_class = get_heuristic("nearest_request_heuristic")

    # Verify that the returned class is exactly
    # the registered NearestRequestHeuristic class.
    assert heuristic_class is NearestRequestHeuristic

    # Verify that the returned class inherits from
    # the abstract direction heuristic interface.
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
        "NearestRequestHeuristic",
        "",
        None,
        123,
    ]
)
def test_get_invalid_heuristic(heuristic_name):
    """
    Verify that get_heuristic() returns None for
    unsupported heuristic names.

    The registry currently recognizes only the exact
    string "nearest_request_heuristic".

    Unsupported names, incorrect capitalization,
    empty strings, and non-string values should
    all return None.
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
    ]
)
def test_heuristic_name_is_exact(heuristic_name):
    """
    Verify that heuristic names require an exact match.

    The registry does not normalize capitalization,
    whitespace, or separators.

    This test documents the current implementation.
    """

    assert get_heuristic(heuristic_name) is None


# --------------------------------------------------------
# Heuristic class versus instance
# --------------------------------------------------------

def test_get_heuristic_returns_class():
    """
    Verify that get_heuristic() returns a class,
    not an initialized heuristic object.

    Elevator is responsible for constructing the
    heuristic and passing itself to the constructor.
    """

    heuristic_class = get_heuristic("nearest_request_heuristic")

    assert isinstance(heuristic_class, type)

    assert heuristic_class is NearestRequestHeuristic


# --------------------------------------------------------
# Heuristic construction
# --------------------------------------------------------

def test_returned_heuristic_can_be_instantiated():
    """
    Verify that the class returned by get_heuristic()
    can be instantiated with an elevator object.

    A simple object is sufficient because the heuristic
    constructor only stores the elevator reference.

    Direction computation is tested separately in
    test_nearest_request_heuristic.py.
    """

    elevator = object()

    heuristic_class = get_heuristic("nearest_request_heuristic")

    heuristic = heuristic_class(elevator)

    # Verify that the returned object is an instance
    # of the registered heuristic class.
    assert isinstance(
        heuristic,
        NearestRequestHeuristic
    )

    # Verify that the original elevator reference is stored.
    assert heuristic.elevator is elevator


# --------------------------------------------------------
# Registry lookup consistency
# --------------------------------------------------------

def test_repeated_heuristic_lookup():
    """
    Verify that repeated lookups return the same
    heuristic class object.

    The registry should not create a new class
    or heuristic instance for each lookup.
    """

    first = get_heuristic("nearest_request_heuristic")
    second = get_heuristic("nearest_request_heuristic")

    assert first is second
    assert first is NearestRequestHeuristic


# --------------------------------------------------------
# Registry does not instantiate heuristics
# --------------------------------------------------------

def test_get_heuristic_does_not_create_instance(monkeypatch):
    """
    Verify that get_heuristic() only returns the class
    without invoking its constructor.

    Temporarily replace NearestRequestHeuristic.__init__()
    with a function that raises an exception if called.

    A successful lookup demonstrates that the registry
    does not instantiate the heuristic.
    """

    def fail_if_called(self, elevator):
        raise AssertionError(
            "Heuristic constructor should not be called"
        )

    monkeypatch.setattr(
        NearestRequestHeuristic,
        "__init__",
        fail_if_called
    )

    # Retrieving the class must not invoke __init__().
    heuristic_class = get_heuristic("nearest_request_heuristic")

    assert heuristic_class is NearestRequestHeuristic
