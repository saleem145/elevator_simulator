from unittest.mock import Mock, call, patch

import pytest

from src.create_elevators import create_identical_elevators


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def mock_elevator():
    """
    Mock the Elevator constructor used by create_elevators.

    This isolates the factory function from:
      - Elevator initialization logic.
      - Direction heuristic construction.
      - Passenger collection initialization.

    Each constructor invocation returns a new Mock object,
    allowing us to verify that independent elevator
    instances are created.

    The patch is applied where Elevator is used:
        src.create_elevators.Elevator

    rather than where Elevator was originally defined.
    """

    with patch("src.create_elevators.Elevator") as mock_class:

        # Maintain a list of constructed mock elevators.
        elevators = []

        def create_mock_elevator(**kwargs):
            """
            Simulate construction of an Elevator.

            Store the supplied constructor arguments
            on the mock for easy inspection.
            """

            elevator = Mock()

            # Preserve the constructor arguments.
            elevator.id = kwargs["elevator_id"]
            elevator.capacity = kwargs["capacity"]

            # Elevator now receives served_floors instead
            # of num_floors.
            elevator.served_floors = frozenset(
                kwargs["served_floors"]
            )

            elevator.heuristic_name = kwargs["heuristic"]
            elevator.current_floor = kwargs["initial_floor"]

            elevators.append(elevator)

            return elevator

        # Each Elevator() call returns a fresh mock object.
        mock_class.side_effect = create_mock_elevator

        yield {
            "class": mock_class,
            "elevators": elevators,
        }


# --------------------------------------------------------
# Basic elevator creation
# --------------------------------------------------------

def test_create_identical_elevators(mock_elevator):
    """
    Verify that the factory creates the requested
    number of elevators.

    All elevators should have:
      - Identical capacity.
      - Identical served floors.
      - Identical heuristic name.

    Elevator IDs should be consecutive starting at zero.
    """

    elevators = create_identical_elevators(
        num_elevators=4,
        num_floors=52,
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 4

    # Verify the factory invoked Elevator four times.
    assert mock_elevator["class"].call_count == 4

    # Verify elevator identities.
    assert [e.id for e in elevators] == [0, 1, 2, 3]

    # Verify shared configuration.
    assert all(e.capacity == 8 for e in elevators)

    assert all(
        e.served_floors == frozenset(range(52))
        for e in elevators
    )

    assert all(
        e.heuristic_name == "nearest_request_heuristic"
        for e in elevators
    )


# --------------------------------------------------------
# Initial floor distribution
# --------------------------------------------------------

@pytest.mark.parametrize(
    "num_floors,num_elevators,expected_floors",
    [
        # A single elevator starts at floor zero.
        (20, 1, [0]),

        # Two elevators start at opposite ends.
        (20, 2, [0, 19]),

        # Three elevators are distributed evenly.
        (20, 3, [0, 9, 19]),

        # Four elevators in a 20-floor building.
        (20, 4, [0, 6, 12, 19]),

        # Five elevators in a 20-floor building.
        (20, 5, [0, 4, 9, 14, 19]),

        # Four elevators in a 52-floor building.
        (52, 4, [0, 17, 34, 51]),

        # Single-floor building.
        (1, 3, [0, 0, 0]),

        # More elevators than floors.
        (3, 5, [0, 0, 1, 1, 2]),
    ]
)
def test_initial_floor_distribution(
    mock_elevator,
    num_floors,
    num_elevators,
    expected_floors
):
    """
    Verify that initial floors are distributed
    approximately evenly throughout the building.

    For multiple elevators, the formula is:

        i * (num_floors - 1) // (num_elevators - 1)

    Integer division rounds down intermediate positions.

    Special cases:
      - One elevator starts at floor zero.
      - One-floor buildings place all elevators at zero.
      - More elevators than floors may share starting floors.

    This test covers both branches of the initial-floor
    conditional expression.
    """

    elevators = create_identical_elevators(
        num_elevators=num_elevators,
        num_floors=num_floors,
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    actual_floors = [
        elevator.current_floor
        for elevator in elevators
    ]

    assert actual_floors == expected_floors

    # Verify the expected number of elevators was created.
    assert len(elevators) == num_elevators

    # Verify every constructor received the correct floor
    # and complete building service area.
    for i, expected_floor in enumerate(expected_floors):

        mock_elevator["class"].assert_any_call(
            elevator_id=i,
            capacity=4,
            served_floors=range(num_floors),
            heuristic="nearest_request_heuristic",
            initial_floor=expected_floor
        )


# --------------------------------------------------------
# Constructor arguments
# --------------------------------------------------------

def test_elevator_constructor_arguments(mock_elevator):
    """
    Verify that the factory forwards all arguments
    correctly to each Elevator constructor.

    The factory converts num_floors into served_floors
    and distributes initial positions evenly.
    """

    create_identical_elevators(
        num_elevators=3,
        num_floors=11,
        capacity=6,
        heuristic="longest_waiting_passenger_heuristic"
    )

    # Expected initial floors:
    #   E0 = 0
    #   E1 = 5
    #   E2 = 10

    expected_calls = [
        call(
            elevator_id=0,
            capacity=6,
            served_floors=range(11),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=0
        ),
        call(
            elevator_id=1,
            capacity=6,
            served_floors=range(11),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=5
        ),
        call(
            elevator_id=2,
            capacity=6,
            served_floors=range(11),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=10
        ),
    ]

    mock_elevator["class"].assert_has_calls(
        expected_calls
    )

    assert mock_elevator["class"].call_count == 3


# --------------------------------------------------------
# Single elevator
# --------------------------------------------------------

def test_single_elevator(mock_elevator):
    """
    Verify that a single elevator is initialized
    at floor zero.

    This also ensures the factory avoids division
    by zero when num_elevators == 1.
    """

    elevators = create_identical_elevators(
        num_elevators=1,
        num_floors=52,
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 1

    assert elevators[0].id == 0
    assert elevators[0].current_floor == 0

    assert elevators[0].served_floors == frozenset(range(52))

    mock_elevator["class"].assert_called_once_with(
        elevator_id=0,
        capacity=8,
        served_floors=range(52),
        heuristic="nearest_request_heuristic",
        initial_floor=0
    )


# --------------------------------------------------------
# Independent elevator instances
# --------------------------------------------------------

def test_independent_elevator_instances(mock_elevator):
    """
    Verify that the factory creates independent
    Elevator objects.

    Each elevator must be a separate instance,
    not multiple references to the same object.
    """

    elevators = create_identical_elevators(
        num_elevators=3,
        num_floors=20,
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert elevators[0] is not elevators[1]
    assert elevators[1] is not elevators[2]
    assert elevators[0] is not elevators[2]

    # Modifying one mock elevator should not modify another.
    elevators[0].current_floor = 7

    assert elevators[1].current_floor == 9
    assert elevators[2].current_floor == 19


# --------------------------------------------------------
# Invalid number of elevators
# --------------------------------------------------------

@pytest.mark.parametrize(
    "num_elevators",
    [0, -1, -5]
)
def test_invalid_num_elevators(
    mock_elevator,
    num_elevators
):
    """
    Verify that the factory rejects zero or negative
    elevator counts.

    Validation must occur before constructing
    any elevator objects.
    """

    with pytest.raises(
        ValueError,
        match="Number of elevators must be positive"
    ):
        create_identical_elevators(
            num_elevators=num_elevators,
            num_floors=20,
            capacity=4,
            heuristic="nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


# --------------------------------------------------------
# Invalid number of floors
# --------------------------------------------------------

@pytest.mark.parametrize(
    "num_floors",
    [0, -1, -10]
)
def test_invalid_num_floors(
    mock_elevator,
    num_floors
):
    """
    Verify that the factory rejects zero or negative
    building floor counts.

    No elevators should be constructed when
    num_floors is invalid.
    """

    with pytest.raises(
        ValueError,
        match="Number of floors must be positive"
    ):
        create_identical_elevators(
            num_elevators=3,
            num_floors=num_floors,
            capacity=4,
            heuristic="nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


# --------------------------------------------------------
# Invalid elevator capacity
# --------------------------------------------------------

@pytest.mark.parametrize(
    "capacity",
    [0, -1, -10]
)
def test_invalid_capacity(
    mock_elevator,
    capacity
):
    """
    Verify that the factory rejects zero or negative
    elevator capacities.

    The factory performs this validation before
    calling the Elevator constructor.
    """

    with pytest.raises(
        ValueError,
        match="Capacity must be positive"
    ):
        create_identical_elevators(
            num_elevators=3,
            num_floors=20,
            capacity=capacity,
            heuristic="nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


# --------------------------------------------------------
# Error propagation
# --------------------------------------------------------

def test_elevator_constructor_error_propagates(mock_elevator):
    """
    Verify that errors raised by Elevator are propagated
    to the caller.

    The factory should not silently ignore errors
    during elevator construction.

    An invalid heuristic is one possible cause.
    """

    mock_elevator["class"].side_effect = ValueError(
        "Must specify valid heuristic"
    )

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        create_identical_elevators(
            num_elevators=3,
            num_floors=20,
            capacity=4,
            heuristic="invalid_heuristic"
        )

    # Construction fails on the first elevator.
    assert mock_elevator["class"].call_count == 1


# --------------------------------------------------------
# Factory return value
# --------------------------------------------------------

def test_factory_returns_list(mock_elevator):
    """
    Verify that the factory returns a Python list
    containing the constructed Elevator objects.

    This is required because System receives a list
    of instantiated elevators.
    """

    elevators = create_identical_elevators(
        num_elevators=3,
        num_floors=20,
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert isinstance(elevators, list)

    assert elevators == mock_elevator["elevators"]


# --------------------------------------------------------
# Different heuristic configurations
# --------------------------------------------------------

@pytest.mark.parametrize(
    "heuristic",
    [
        "nearest_request_heuristic",
        "longest_waiting_passenger_heuristic"
    ]
)
def test_heuristic_forwarding(
    mock_elevator,
    heuristic
):
    """
    Verify that the factory forwards the selected
    heuristic name to every Elevator constructor.

    The factory does not interpret heuristic names.
    Each Elevator is responsible for resolving and
    constructing its direction heuristic.
    """

    create_identical_elevators(
        num_elevators=3,
        num_floors=20,
        capacity=4,
        heuristic=heuristic
    )

    for constructor_call in mock_elevator["class"].call_args_list:

        assert constructor_call.kwargs["heuristic"] == heuristic
