from unittest.mock import Mock, call, patch

import pytest

from src.create_elevators import (
    create_identical_elevators,
    create_zoned_elevators,
    create_express_elevators,
)


# ========================================================
# FIXTURES
# ========================================================

@pytest.fixture
def mock_elevator():
    """
    Mock the Elevator constructor.

    This isolates the factory functions from the actual
    Elevator implementation.

    Each constructor call returns a separate mock elevator.
    """

    with patch("src.create_elevators.Elevator") as mock_class:

        elevators = []

        def construct(**kwargs):
            elevator = Mock()

            elevator.id = kwargs["elevator_id"]
            elevator.capacity = kwargs["capacity"]
            elevator.served_floors = frozenset(
                kwargs["served_floors"]
            )
            elevator.heuristic_name = kwargs["heuristic"]

            initial_floor = kwargs["initial_floor"]

            elevator.current_floor = (
                min(elevator.served_floors)
                if initial_floor is None
                else initial_floor
            )

            elevators.append(elevator)
            return elevator

        mock_class.side_effect = construct

        yield {
            "class": mock_class,
            "elevators": elevators,
        }


# ========================================================
# PART 1: IDENTICAL ELEVATORS
# ========================================================

def test_create_identical_elevators(mock_elevator):
    """
    Verify elevator count, sequential IDs, capacity,
    heuristic, and identical service areas.
    """

    elevators = create_identical_elevators(
        num_elevators=4,
        num_floors=52,
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 4
    assert [e.id for e in elevators] == [0, 1, 2, 3]
    assert [e.current_floor for e in elevators] == [
        0, 17, 34, 51
    ]

    assert all(e.capacity == 8 for e in elevators)

    assert all(
        e.served_floors == frozenset(range(52))
        for e in elevators
    )

    assert all(
        e.heuristic_name == "nearest_request_heuristic"
        for e in elevators
    )

    assert mock_elevator["class"].call_count == 4


@pytest.mark.parametrize(
    "num_floors,num_elevators,expected",
    [
        (20, 1, [0]),
        (20, 2, [0, 19]),
        (20, 3, [0, 9, 19]),
        (20, 4, [0, 6, 12, 19]),
        (20, 5, [0, 4, 9, 14, 19]),
        (52, 4, [0, 17, 34, 51]),
        (1, 3, [0, 0, 0]),
        (3, 5, [0, 0, 1, 1, 2]),
    ]
)
def test_identical_initial_floor_distribution(
    mock_elevator,
    num_floors,
    num_elevators,
    expected
):
    """
    Verify evenly distributed initial floors.

    Also cover:
      - A single elevator.
      - A single-floor building.
      - More elevators than floors.
    """

    elevators = create_identical_elevators(
        num_elevators=num_elevators,
        num_floors=num_floors,
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert [e.current_floor for e in elevators] == expected

    for i, floor in enumerate(expected):
        mock_elevator["class"].assert_any_call(
            elevator_id=i,
            capacity=4,
            served_floors=range(num_floors),
            heuristic="nearest_request_heuristic",
            initial_floor=floor
        )


def test_identical_constructor_arguments(mock_elevator):
    """
    Verify that all constructor arguments are forwarded.
    """

    create_identical_elevators(
        num_elevators=3,
        num_floors=11,
        capacity=6,
        heuristic="longest_waiting_passenger_heuristic"
    )

    expected = [
        call(
            elevator_id=i,
            capacity=6,
            served_floors=range(11),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=floor
        )
        for i, floor in enumerate([0, 5, 10])
    ]

    assert mock_elevator["class"].call_args_list == expected


def test_identical_independent_instances(mock_elevator):
    """
    Verify that each elevator is a separate object.
    """

    elevators = create_identical_elevators(
        3, 20, 4, "nearest_request_heuristic"
    )

    assert len({id(e) for e in elevators}) == 3

    elevators[0].current_floor = 7

    assert elevators[1].current_floor == 9
    assert elevators[2].current_floor == 19


@pytest.mark.parametrize("count", [0, -1, -5])
def test_identical_invalid_count(mock_elevator, count):
    """
    Reject zero or negative elevator counts.
    """

    with pytest.raises(
        ValueError,
        match="Number of elevators must be positive"
    ):
        create_identical_elevators(
            count, 20, 4, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("floors", [0, -1, -10])
def test_identical_invalid_floors(mock_elevator, floors):
    """
    Reject zero or negative building floor counts.
    """

    with pytest.raises(
        ValueError,
        match="Number of floors must be positive"
    ):
        create_identical_elevators(
            3, floors, 4, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_identical_invalid_capacity(mock_elevator, capacity):
    """
    Reject nonpositive elevator capacity.
    """

    with pytest.raises(
        ValueError,
        match="Capacity must be positive"
    ):
        create_identical_elevators(
            3, 20, capacity, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


def test_identical_constructor_error(mock_elevator):
    """
    Verify that errors from Elevator propagate to the caller.
    """

    mock_elevator["class"].side_effect = ValueError(
        "Must specify valid heuristic"
    )

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        create_identical_elevators(
            3, 20, 4, "invalid_heuristic"
        )

    assert mock_elevator["class"].call_count == 1


def test_identical_returns_list(mock_elevator):
    """
    Verify that the factory returns the constructed objects.
    """

    elevators = create_identical_elevators(
        3, 20, 4, "nearest_request_heuristic"
    )

    assert isinstance(elevators, list)
    assert elevators == mock_elevator["elevators"]


@pytest.mark.parametrize(
    "heuristic",
    [
        "nearest_request_heuristic",
        "longest_waiting_passenger_heuristic",
    ]
)
def test_identical_heuristic_forwarding(
    mock_elevator,
    heuristic
):
    """
    Verify that the selected heuristic is forwarded
    to every elevator.
    """

    create_identical_elevators(3, 20, 4, heuristic)

    for constructor_call in mock_elevator["class"].call_args_list:
        assert constructor_call.kwargs["heuristic"] == heuristic


# ========================================================
# PART 2: ZONED ELEVATORS
# ========================================================

def test_create_zoned_elevators(mock_elevator):
    """
    Verify that each zone creates one elevator.

    Zone tuples contain only:
        (start_floor, end_floor)

    Initial floors are supplied separately.
    """

    zones = [
        (0, 17),
        (18, 34),
        (35, 51),
    ]

    initial_floors = [0, 20, 40]

    elevators = create_zoned_elevators(
        zones=zones,
        initial_floors=initial_floors,
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 3
    assert [e.id for e in elevators] == [0, 1, 2]

    assert [e.served_floors for e in elevators] == [
        frozenset(range(0, 18)),
        frozenset(range(18, 35)),
        frozenset(range(35, 52)),
    ]

    assert [e.current_floor for e in elevators] == [
        0, 20, 40
    ]

    assert all(e.capacity == 8 for e in elevators)

    assert mock_elevator["class"].call_count == 3


def test_zoned_constructor_arguments(mock_elevator):
    """
    Verify inclusive floor ranges and correct forwarding
    of initial positions, capacity, and heuristic.
    """

    zones = [
        (0, 9),
        (10, 19),
        (20, 29),
    ]

    create_zoned_elevators(
        zones=zones,
        initial_floors=[0, 15, 25],
        capacity=6,
        heuristic="longest_waiting_passenger_heuristic"
    )

    expected = [
        call(
            elevator_id=i,
            capacity=6,
            served_floors=range(start, end + 1),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=initial
        )
        for i, ((start, end), initial) in enumerate(
            zip(zones, [0, 15, 25])
        )
    ]

    assert mock_elevator["class"].call_args_list == expected


def test_single_zoned_elevator(mock_elevator):
    """
    Verify a single zoned elevator.
    """

    elevators = create_zoned_elevators(
        zones=[(10, 20)],
        initial_floors=[15],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 1
    assert elevators[0].id == 0
    assert elevators[0].current_floor == 15
    assert elevators[0].served_floors == frozenset(range(10, 21))


def test_single_floor_zone(mock_elevator):
    """
    Verify that a zone may contain only one floor.
    """

    elevators = create_zoned_elevators(
        zones=[(10, 10)],
        initial_floors=[10],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert elevators[0].served_floors == frozenset({10})


def test_zoned_inclusive_range(mock_elevator):
    """
    Verify that both zone endpoints are included.
    """

    elevators = create_zoned_elevators(
        zones=[(5, 10)],
        initial_floors=[5],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert elevators[0].served_floors == frozenset(
        {5, 6, 7, 8, 9, 10}
    )


def test_overlapping_zones(mock_elevator):
    """
    Verify that overlapping service areas are supported.
    """

    zones = [
        (0, 20),
        (10, 30),
        (20, 40),
    ]

    elevators = create_zoned_elevators(
        zones=zones,
        initial_floors=[0, 15, 25],
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert [e.served_floors for e in elevators] == [
        frozenset(range(0, 21)),
        frozenset(range(10, 31)),
        frozenset(range(20, 41)),
    ]


def test_identical_zones(mock_elevator):
    """
    Verify multiple elevators serving the same zone.
    """

    elevators = create_zoned_elevators(
        zones=[(0, 19)] * 3,
        initial_floors=[0, 10, 19],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert len(elevators) == 3

    assert all(
        e.served_floors == frozenset(range(20))
        for e in elevators
    )

    assert [e.current_floor for e in elevators] == [
        0, 10, 19
    ]


def test_zoned_default_initial_floor(mock_elevator):
    """
    Verify that None is forwarded and the mock
    reproduces the Elevator default position.
    """

    elevators = create_zoned_elevators(
        zones=[(10, 20)],
        initial_floors=[None],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert elevators[0].current_floor == 10

    mock_elevator["class"].assert_called_once_with(
        elevator_id=0,
        capacity=4,
        served_floors=range(10, 21),
        heuristic="nearest_request_heuristic",
        initial_floor=None
    )


@pytest.mark.parametrize("zones", [[], ()])
def test_zoned_empty_zones(mock_elevator, zones):
    """
    Reject an empty zone collection.
    """

    with pytest.raises(
        ValueError,
        match="At least one elevator zone is required"
    ):
        create_zoned_elevators(
            zones, [], 4, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("initial_floors", [[], [0, 1]])
def test_zoned_mismatched_initial_floors(
    mock_elevator,
    initial_floors
):
    """
    Require one initial floor for every zone.
    """

    with pytest.raises(
        ValueError,
        match="Number of zones and initial floors must match"
    ):
        create_zoned_elevators(
            [(0, 10)],
            initial_floors,
            4,
            "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_zoned_invalid_capacity(mock_elevator, capacity):
    """
    Reject nonpositive capacity.
    """

    with pytest.raises(
        ValueError,
        match="Capacity must be positive"
    ):
        create_zoned_elevators(
            [(0, 10)], [0], capacity,
            "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize(
    "zone",
    [
        (-1, 10),
        (0, -1),
        (0.5, 10),
        (0, 10.5),
        (True, 10),
        (0, False),
        ("0", 10),
        (0, "10"),
    ]
)
def test_zoned_invalid_floor_values(mock_elevator, zone):
    """
    Reject negative, noninteger, boolean, and string
    zone boundaries.
    """

    with pytest.raises(
        ValueError,
        match="Invalid zone floor"
    ):
        create_zoned_elevators(
            [zone], [0], 4, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


def test_zoned_reversed_range(mock_elevator):
    """
    Reject zones whose starting floor exceeds
    their ending floor.
    """

    with pytest.raises(
        ValueError,
        match="Zone start floor exceeds end floor"
    ):
        create_zoned_elevators(
            [(20, 10)], [15], 4,
            "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize(
    "initial_floor",
    [-1, 9, 21, 100]
)
def test_zoned_invalid_initial_floor(initial_floor):
    """
    Use the real Elevator to verify invalid initial
    positions are rejected.
    """

    with pytest.raises(
        ValueError,
        match="Invalid initial floor"
    ):
        create_zoned_elevators(
            [(10, 20)],
            [initial_floor],
            4,
            "nearest_request_heuristic"
        )


def test_zoned_constructor_error(mock_elevator):
    """
    Verify propagation of Elevator constructor errors.
    """

    mock_elevator["class"].side_effect = ValueError(
        "Must specify valid heuristic"
    )

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        create_zoned_elevators(
            [(0, 10)], [0], 4, "invalid_heuristic"
        )

    assert mock_elevator["class"].call_count == 1


def test_zoned_independent_instances(mock_elevator):
    """
    Verify that zoned elevators are independent objects.
    """

    elevators = create_zoned_elevators(
        zones=[(0, 10), (11, 20), (21, 30)],
        initial_floors=[0, 15, 25],
        capacity=4,
        heuristic="nearest_request_heuristic"
    )

    assert len({id(e) for e in elevators}) == 3

    elevators[0].current_floor = 7

    assert elevators[1].current_floor == 15
    assert elevators[2].current_floor == 25


def test_zoned_returns_list(mock_elevator):
    """
    Verify that the factory returns the constructed list.
    """

    elevators = create_zoned_elevators(
        [(0, 10), (11, 20)],
        [0, 15],
        4,
        "nearest_request_heuristic"
    )

    assert isinstance(elevators, list)
    assert elevators == mock_elevator["elevators"]


@pytest.mark.parametrize(
    "heuristic",
    [
        "nearest_request_heuristic",
        "longest_waiting_passenger_heuristic",
    ]
)
def test_zoned_heuristic_forwarding(mock_elevator, heuristic):
    """
    Verify that each zoned elevator receives
    the specified heuristic.
    """

    create_zoned_elevators(
        [(0, 10), (11, 20)],
        [0, 15],
        4,
        heuristic
    )

    for constructor_call in mock_elevator["class"].call_args_list:
        assert constructor_call.kwargs["heuristic"] == heuristic


# ========================================================
# PART 3: EXPRESS ELEVATORS
# ========================================================

@pytest.mark.parametrize(
    "stops,initial_floors,expected",
    [
        (
            [{0, *range(10, 20)}],
            [0],
            [frozenset({0, *range(10, 20)})]
        ),
        (
            [{0, 10, 20}, {0, *range(30, 40)}],
            [20, 30],
            [
                frozenset({0, 10, 20}),
                frozenset({0, *range(30, 40)})
            ]
        ),
        (
            [{7}],
            [None],
            [frozenset({7})]
        ),
        (
            [{0, 5}, {0, 5}],
            [0, 5],
            [frozenset({0, 5}), frozenset({0, 5})]
        ),
    ]
)
def test_create_express_elevators(
    mock_elevator,
    stops,
    initial_floors,
    expected
):
    """
    Verify that one elevator is created per stop set.

    Express elevators may serve noncontiguous floors.

    Check IDs, stopping floors, initial positions,
    capacity, and independent instances.
    """

    elevators = create_express_elevators(
        stops=stops,
        initial_floors=initial_floors,
        capacity=8,
        heuristic="nearest_request_heuristic"
    )

    assert isinstance(elevators, list)
    assert len(elevators) == len(stops)

    assert [e.id for e in elevators] == list(range(len(stops)))

    assert [e.served_floors for e in elevators] == expected

    assert [e.current_floor for e in elevators] == [
        min(floors) if initial is None else initial
        for floors, initial in zip(expected, initial_floors)
    ]

    assert all(e.capacity == 8 for e in elevators)

    assert len({id(e) for e in elevators}) == len(elevators)

    assert mock_elevator["class"].call_count == len(stops)


def test_express_constructor_arguments(mock_elevator):
    """
    Verify that immutable stopping sets, initial positions,
    capacity, and heuristic are forwarded correctly.
    """

    stops = [
        {0, *range(10, 20)},
        {0, 25, 50}
    ]

    create_express_elevators(
        stops=stops,
        initial_floors=[None, 25],
        capacity=6,
        heuristic="longest_waiting_passenger_heuristic"
    )

    assert mock_elevator["class"].call_args_list == [
        call(
            elevator_id=0,
            capacity=6,
            served_floors=frozenset(stops[0]),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=None
        ),
        call(
            elevator_id=1,
            capacity=6,
            served_floors=frozenset(stops[1]),
            heuristic="longest_waiting_passenger_heuristic",
            initial_floor=25
        ),
    ]


@pytest.mark.parametrize("stops", [[], ()])
def test_express_empty_stops(mock_elevator, stops):
    """
    Reject an empty express-elevator configuration.
    """

    with pytest.raises(
        ValueError,
        match="At least one elevator stop configuration is required"
    ):
        create_express_elevators(
            stops, [], 4, "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("initial_floors", [[], [0, 1]])
def test_express_mismatched_initial_floors(
    mock_elevator,
    initial_floors
):
    """
    Require one initial floor per express elevator.
    """

    with pytest.raises(
        ValueError,
        match="Number of stops and initial floors must match"
    ):
        create_express_elevators(
            [{0, 10}],
            initial_floors,
            4,
            "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize("capacity", [0, -1, -10])
def test_express_invalid_capacity(mock_elevator, capacity):
    """
    Reject zero or negative passenger capacity.
    """

    with pytest.raises(
        ValueError,
        match="Capacity must be positive"
    ):
        create_express_elevators(
            [{0, 10}],
            [0],
            capacity,
            "nearest_request_heuristic"
        )

    mock_elevator["class"].assert_not_called()


@pytest.mark.parametrize(
    "bad_stops",
    [
        set(),
        {-1, 0},
        {0, 1.5},
        {False, 10},
        {0, "10"},
    ]
)
def test_express_invalid_served_floors(bad_stops):
    """
    Verify that the real Elevator rejects:
      - Empty stopping sets.
      - Negative floors.
      - Fractional floors.
      - Boolean floors.
      - String floors.
    """

    with pytest.raises(ValueError):
        create_express_elevators(
            [bad_stops],
            [None],
            4,
            "nearest_request_heuristic"
        )


@pytest.mark.parametrize(
    "initial_floor",
    [-1, 5, 11, 1.5]
)
def test_express_invalid_initial_floor(initial_floor):
    """
    Verify that the initial floor must be a valid
    served floor.

    Validation is delegated to the real Elevator.
    """

    with pytest.raises(
        ValueError,
        match="Invalid initial floor"
    ):
        create_express_elevators(
            [{0, 10}],
            [initial_floor],
            4,
            "nearest_request_heuristic"
        )


def test_express_constructor_error(mock_elevator):
    """
    Verify that errors raised by Elevator are propagated.
    """

    mock_elevator["class"].side_effect = ValueError(
        "Must specify valid heuristic"
    )

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        create_express_elevators(
            [{0, 10}],
            [0],
            4,
            "invalid_heuristic"
        )

    assert mock_elevator["class"].call_count == 1


def test_express_stops_are_immutable_copies(mock_elevator):
    """
    Verify that changing the caller's stop set does not
    change an elevator's service configuration.
    """

    stops = [{0, 10}]

    elevators = create_express_elevators(
        stops,
        [0],
        4,
        "nearest_request_heuristic"
    )

    # Modify the caller's original set.
    stops[0].add(20)

    # The constructed elevator retains its original stops.
    assert elevators[0].served_floors == frozenset({0, 10})

    assert (
        mock_elevator["class"].call_args.kwargs["served_floors"]
        == frozenset({0, 10})
    )
