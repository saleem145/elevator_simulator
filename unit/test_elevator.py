from unittest.mock import Mock

import pytest

from src.elevator import Elevator
from src.passenger import Passenger


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevator():
    """
    Create a fresh elevator for each test.

    The elevator serves floors 0 through 19 and starts
    at floor zero.

    Replace its direction heuristic with a mock so that
    elevator behavior can be tested independently of
    the direction-selection algorithm.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors=range(20),
        heuristic="nearest_request_heuristic",
        initial_floor=0
    )

    elevator.heuristic = Mock()
    elevator.heuristic.compute_direction.return_value = Elevator.IDLE

    return elevator


@pytest.fixture
def passenger():
    """
    Create a passenger requesting travel from floor
    zero to floor five at simulation time zero.
    """

    return Passenger(
        passenger_id="P1",
        source=0,
        destination=5,
        request_time=0
    )


# --------------------------------------------------------
# Elevator initialization
# --------------------------------------------------------

def test_initialization(elevator):
    """
    Verify elevator configuration and initial state.

    The elevator should start at floor zero, be idle,
    contain no passengers, and have full capacity.
    """

    assert elevator.id == 0
    assert elevator.capacity == 4
    assert elevator.served_floors == frozenset(range(20))

    assert elevator.current_floor == 0
    assert elevator.direction == Elevator.IDLE

    assert not elevator.has_waiting_passengers()
    assert not elevator.has_onboard_passengers()

    assert elevator.available_capacity() == 4


def test_custom_initial_floor():
    """
    Verify that an explicitly specified initial floor
    is respected.
    """

    elevator = Elevator(
        elevator_id=1,
        capacity=4,
        served_floors=range(20),
        heuristic="nearest_request_heuristic",
        initial_floor=10
    )

    assert elevator.current_floor == 10
    assert elevator.direction == Elevator.IDLE


@pytest.mark.parametrize(
    "capacity,served_floors,initial_floor,error",
    [
        (0, range(20), 0, "Capacity must be positive"),
        (-1, range(20), 0, "Capacity must be positive"),
        (4, [], None, "Elevator must serve at least one floor"),
        (4, [-1, 0, 1], None, "Invalid served floor"),
        (4, [0, 1.5, 2], None, "Invalid served floor"),
        (4, [False, 1, 2], None, "Invalid served floor"),
        (4, range(20), -1, "Invalid initial floor"),
        (4, range(20), 20, "Invalid initial floor"),
        (4, {0, 5, 10}, 7, "Invalid initial floor"),
    ]
)
def test_invalid_initialization(
    capacity, served_floors, initial_floor, error
):
    """
    Verify that invalid elevator configurations raise
    ValueError with the expected error message.

    Tests:
      - Zero and negative capacity.
      - Empty served-floor collections.
      - Negative, fractional, and boolean floor values.
      - Initial floors outside the service area.
    """

    with pytest.raises(ValueError, match=error):
        Elevator(
            elevator_id=0,
            capacity=capacity,
            served_floors=served_floors,
            heuristic="nearest_request_heuristic",
            initial_floor=initial_floor
        )


def test_invalid_heuristic():
    """
    Verify that an unknown direction heuristic is
    rejected during initialization.
    """

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        Elevator(
            elevator_id=0,
            capacity=4,
            served_floors=range(20),
            heuristic="invalid_heuristic",
            initial_floor=0
        )


# --------------------------------------------------------
# Passenger assignment
# --------------------------------------------------------

def test_add_waiting_up(elevator, passenger):
    """
    Verify that an upward-travelling passenger is
    added to the upward waiting collection.
    """

    elevator.add_waiting_passenger(passenger)

    assert elevator.waiting_passenger_count() == 1

    assert elevator.waiting_passenger_count(
        floor=0,
        direction=Elevator.UP
    ) == 1

    assert elevator.waiting_passenger_count(
        direction=Elevator.DOWN
    ) == 0


def test_add_waiting_down(elevator):
    """
    Verify that a downward-travelling passenger is
    added to the downward waiting collection.
    """

    passenger = Passenger("P1", 10, 2, 0)

    elevator.add_waiting_passenger(passenger)

    assert elevator.waiting_passenger_count(
        floor=10,
        direction=Elevator.DOWN
    ) == 1

    assert elevator.waiting_passenger_count(
        direction=Elevator.UP
    ) == 0


def test_multiple_waiting_passengers(elevator):
    """
    Verify passenger counts across different pickup
    floors and travel directions.
    """

    passengers = [
        Passenger("P1", 0, 5, 0),
        Passenger("P2", 0, 8, 0),
        Passenger("P3", 10, 2, 0),
        Passenger("P4", 15, 5, 0),
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    assert elevator.waiting_passenger_count() == 4

    assert elevator.waiting_passenger_count(
        direction=Elevator.UP
    ) == 2

    assert elevator.waiting_passenger_count(
        direction=Elevator.DOWN
    ) == 2


def test_invalid_source_floor(elevator):
    """
    Verify that passengers requesting pickup outside
    the elevator's service area cannot be assigned.
    """

    passenger = Passenger("P1", 20, 5, 0)

    with pytest.raises(
        ValueError,
        match="Source floor not served"
    ):
        elevator.add_waiting_passenger(passenger)


def test_invalid_destination_floor(elevator):
    """
    Verify that passengers with destinations outside
    the elevator's service area cannot be assigned.
    """

    passenger = Passenger("P1", 0, 20, 0)

    with pytest.raises(
        ValueError,
        match="Destination floor not served"
    ):
        elevator.add_waiting_passenger(passenger)


def test_add_already_boarded_passenger(elevator, passenger):
    """
    Verify that a passenger who has already boarded
    cannot be added to a waiting collection.
    """

    passenger.board(0)

    with pytest.raises(
        ValueError,
        match="Passenger is not waiting"
    ):
        elevator.add_waiting_passenger(passenger)


# --------------------------------------------------------
# Passenger counts and capacity
# --------------------------------------------------------

def test_initial_capacity(elevator):
    """
    Verify that an empty elevator has its full
    passenger capacity available.
    """

    assert elevator.available_capacity() == 4


def test_capacity_after_boarding(elevator):
    """
    Verify that available capacity decreases when
    passengers board the elevator.
    """

    passengers = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(3)
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    assert elevator.travelling_passenger_count() == 3
    assert elevator.available_capacity() == 1


def test_travelling_passenger_counts(elevator):
    """
    Verify that onboard passengers can be counted
    by destination floor and travel direction.
    """

    passengers = [
        Passenger("P1", 0, 5, 0),
        Passenger("P2", 0, 5, 0),
        Passenger("P3", 0, 8, 0),
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    assert elevator.travelling_passenger_count() == 3

    assert elevator.travelling_passenger_count(
        floor=5,
        direction=Elevator.UP
    ) == 2

    assert elevator.travelling_passenger_count(
        floor=8,
        direction=Elevator.UP
    ) == 1


def test_invalid_count_direction(elevator):
    """
    Verify that passenger-count methods reject
    unsupported direction values.
    """

    with pytest.raises(ValueError):
        elevator.waiting_passenger_count(direction=5)

    with pytest.raises(ValueError):
        elevator.travelling_passenger_count(direction=5)


# --------------------------------------------------------
# Direction control
# --------------------------------------------------------

@pytest.mark.parametrize(
    "direction",
    [
        Elevator.IDLE,
        Elevator.UP,
        Elevator.DOWN,
    ]
)
def test_set_direction(elevator, direction):
    """
    Verify that the elevator accepts each supported
    direction value.
    """

    elevator.set_direction(direction)

    assert elevator.direction == direction


@pytest.mark.parametrize(
    "direction",
    [-2, 2, 10]
)
def test_invalid_direction(elevator, direction):
    """
    Verify that unsupported direction values raise
    ValueError without modifying the existing direction.
    """

    elevator.set_direction(Elevator.UP)

    with pytest.raises(ValueError):
        elevator.set_direction(direction)

    assert elevator.direction == Elevator.UP


# --------------------------------------------------------
# Elevator movement
# --------------------------------------------------------

def test_move_up(elevator):
    """
    Verify that an elevator travelling UP moves
    exactly one floor per movement operation.
    """

    elevator.set_direction(Elevator.UP)

    assert elevator.move_one_floor()
    assert elevator.current_floor == 1

    assert elevator.move_one_floor()
    assert elevator.current_floor == 2


def test_move_down(elevator):
    """
    Verify that an elevator travelling DOWN moves
    exactly one floor per movement operation.
    """

    elevator.current_floor = 10
    elevator.set_direction(Elevator.DOWN)

    assert elevator.move_one_floor()
    assert elevator.current_floor == 9

    assert elevator.move_one_floor()
    assert elevator.current_floor == 8


def test_move_idle(elevator):
    """
    Verify that an idle elevator does not move.
    """

    elevator.set_direction(Elevator.IDLE)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 0


def test_upper_boundary(elevator):
    """
    Verify that an elevator cannot move above
    its highest served floor.
    """

    elevator.current_floor = 19
    elevator.set_direction(Elevator.UP)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 19


def test_lower_boundary(elevator):
    """
    Verify that an elevator cannot move below
    its lowest served floor.
    """

    elevator.current_floor = 0
    elevator.set_direction(Elevator.DOWN)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 0


# --------------------------------------------------------
# Passenger pickup
# --------------------------------------------------------

def test_pickup_up(elevator, passenger):
    """
    Verify that an upward passenger boards correctly.

    Boarding should remove the passenger from the waiting
    queue, record pickup time, and add them to the onboard
    collection.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(0, 2)

    assert list(boarded) == [passenger]

    assert passenger.pickup_time == 2
    assert passenger.is_onboard

    assert elevator.waiting_passenger_count() == 0
    assert elevator.travelling_passenger_count() == 1


def test_pickup_down(elevator):
    """
    Verify that a downward passenger is placed into
    the travelling_down collection after boarding.
    """

    passenger = Passenger("P1", 10, 2, 0)

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.DOWN)

    boarded = elevator.pickup_passengers(10, 2)

    assert list(boarded) == [passenger]

    assert elevator.travelling_passenger_count(
        direction=Elevator.DOWN
    ) == 1


def test_pickup_capacity_limit(elevator):
    """
    Verify that no more than the elevator's capacity
    can board at once.

    Remaining passengers must stay in FIFO order
    in the waiting collection.
    """

    passengers = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(6)
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(0, 0)

    assert len(boarded) == 4
    assert list(boarded) == passengers[:4]

    assert elevator.travelling_passenger_count() == 4
    assert elevator.waiting_passenger_count() == 2
    assert elevator.available_capacity() == 0


def test_pickup_full_elevator(elevator):
    """
    Verify that a full elevator cannot board
    additional passengers.
    """

    passengers = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(5)
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    # The fifth passenger remains waiting.
    boarded = elevator.pickup_passengers(0, 1)

    assert len(boarded) == 0
    assert elevator.waiting_passenger_count() == 1


def test_pickup_wrong_direction(elevator):
    """
    Verify that an upward-travelling elevator does
    not board downward-travelling passengers.
    """

    passenger = Passenger("P1", 10, 2, 0)

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(10, 0)

    assert len(boarded) == 0
    assert passenger.is_waiting


def test_pickup_idle(elevator, passenger):
    """
    Verify that an idle elevator cannot pick up passengers.
    """

    elevator.add_waiting_passenger(passenger)

    with pytest.raises(ValueError):
        elevator.pickup_passengers(0, 0)


def test_pickup_empty_floor(elevator):
    """
    Verify that pickup at a floor with no waiting
    passengers returns an empty collection.
    """

    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(5, 0)

    assert len(boarded) == 0


# --------------------------------------------------------
# Passenger dropoff
# --------------------------------------------------------

def test_dropoff(elevator, passenger):
    """
    Verify that a passenger exits at their destination,
    records dropoff time, and is removed from the
    onboard collection.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    dropped = elevator.dropoff_passengers(5, 10)

    assert list(dropped) == [passenger]

    assert passenger.dropoff_time == 10
    assert passenger.is_completed

    assert elevator.travelling_passenger_count() == 0


def test_dropoff_multiple_passengers(elevator):
    """
    Verify that all passengers sharing a destination
    are dropped off together.
    """

    passengers = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(3)
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    dropped = elevator.dropoff_passengers(5, 10)

    assert list(dropped) == passengers
    assert all(p.is_completed for p in passengers)


def test_dropoff_wrong_floor(elevator, passenger):
    """
    Verify that passengers remain onboard when the
    elevator is not at their destination.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    dropped = elevator.dropoff_passengers(3, 5)

    assert len(dropped) == 0
    assert passenger.is_onboard
    assert elevator.travelling_passenger_count() == 1


def test_capacity_restored_after_dropoff(elevator, passenger):
    """
    Verify that available capacity increases
    after passengers exit.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    assert elevator.available_capacity() == 3

    elevator.dropoff_passengers(5, 10)

    assert elevator.available_capacity() == 4


# --------------------------------------------------------
# Elevator update with mocked direction heuristic
# --------------------------------------------------------

def test_update_uses_heuristic(elevator):
    """
    Verify that update() invokes the direction heuristic
    when no passengers are onboard.

    Force the heuristic to return UP and verify movement.
    """

    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(0)

    elevator.heuristic.compute_direction.assert_called_once_with()

    assert elevator.direction == Elevator.UP
    assert elevator.current_floor == 1

    assert event["moved"] is True
    assert event["floor"] == 1


def test_update_idle(elevator):
    """
    Verify that an elevator remains stationary when
    the heuristic returns IDLE.
    """

    elevator.heuristic.compute_direction.return_value = Elevator.IDLE

    event = elevator.update(0)

    assert elevator.current_floor == 0
    assert elevator.direction == Elevator.IDLE

    assert event["moved"] is False
    assert len(event["boarded"]) == 0
    assert len(event["dropped_off"]) == 0


def test_update_boarding_prevents_movement(elevator, passenger):
    """
    Verify that boarding consumes a simulation time step.

    An elevator should not move during a time step
    in which a passenger boards.
    """

    elevator.add_waiting_passenger(passenger)

    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(0)

    assert list(event["boarded"]) == [passenger]

    assert elevator.current_floor == 0
    assert event["moved"] is False

    assert passenger.is_onboard


def test_update_does_not_call_heuristic_when_onboard(
    elevator,
    passenger
):
    """
    Verify that the direction heuristic is not consulted
    while passengers remain onboard.

    The elevator should retain its current direction.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    elevator.heuristic.compute_direction.reset_mock()

    event = elevator.update(1)

    elevator.heuristic.compute_direction.assert_not_called()

    assert elevator.direction == Elevator.UP
    assert elevator.current_floor == 1
    assert event["moved"] is True


def test_update_dropoff_prevents_movement(elevator, passenger):
    """
    Verify that dropping off passengers consumes
    a simulation time step.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    # Place the elevator at the destination floor.
    elevator.current_floor = 5

    event = elevator.update(10)

    assert list(event["dropped_off"]) == [passenger]

    assert passenger.is_completed
    assert elevator.current_floor == 5
    assert event["moved"] is False


def test_update_dropoff_before_pickup(elevator):
    """
    Verify that dropoff occurs before pickup.

    Passengers exiting at a floor free capacity
    for passengers waiting at that same floor.
    """

    # Fill the elevator with four passengers.
    onboard = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(4)
    ]

    for passenger in onboard:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    assert elevator.available_capacity() == 0

    # Add a passenger waiting at the dropoff floor.
    waiting = Passenger("P5", 5, 10, 0)
    elevator.add_waiting_passenger(waiting)

    elevator.current_floor = 5

    # After dropoff, the heuristic selects UP.
    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(10)

    assert len(event["dropped_off"]) == 4
    assert list(event["boarded"]) == [waiting]

    assert waiting.is_onboard
    assert elevator.travelling_passenger_count() == 1
    assert elevator.current_floor == 5


def test_update_direction_change(elevator):
    """
    Verify that successive heuristic decisions can
    change the elevator's direction.

    Direction is recomputed whenever the elevator
    has no onboard passengers.
    """

    elevator.current_floor = 5

    elevator.heuristic.compute_direction.side_effect = [
        Elevator.UP,
        Elevator.DOWN,
        Elevator.IDLE
    ]

    # First update: move upward.
    elevator.update(0)

    assert elevator.current_floor == 6
    assert elevator.direction == Elevator.UP

    # Second update: reverse and move downward.
    elevator.update(1)

    assert elevator.current_floor == 5
    assert elevator.direction == Elevator.DOWN

    # Third update: become idle.
    elevator.update(2)

    assert elevator.current_floor == 5
    assert elevator.direction == Elevator.IDLE

    assert elevator.heuristic.compute_direction.call_count == 3


# --------------------------------------------------------
# Elevator status
# --------------------------------------------------------

def test_has_waiting_passengers(elevator, passenger):
    """
    Verify that the elevator detects passengers
    waiting to be picked up.
    """

    assert not elevator.has_waiting_passengers()

    elevator.add_waiting_passenger(passenger)

    assert elevator.has_waiting_passengers()


def test_has_onboard_passengers(elevator, passenger):
    """
    Verify that the elevator detects passengers
    currently travelling inside it.
    """

    assert not elevator.has_onboard_passengers()

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    assert elevator.has_onboard_passengers()


# --------------------------------------------------------
# String representation
# --------------------------------------------------------

def test_string_representation(elevator):
    """
    Verify that the string representation includes
    elevator ID, floor, direction, and occupancy.
    """

    assert str(elevator) == (
        "Elevator 0: floor=0, direction=0, passengers=0/4"
    )


def test_string_representation_with_passengers(
    elevator,
    passenger
):
    """
    Verify that the string representation reflects
    the number of onboard passengers.
    """

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    assert str(elevator) == (
        "Elevator 0: floor=0, direction=1, passengers=1/4"
    )


# --------------------------------------------------------
# Default initial floor and service-area behavior
# --------------------------------------------------------

def test_default_initial_floor():
    """
    Verify that an elevator starts at the minimum
    served floor when initial_floor is omitted.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={5, 10, 15},
        heuristic="nearest_request_heuristic"
    )

    assert elevator.current_floor == 5
    assert elevator.direction == Elevator.IDLE


def test_explicit_initial_floor():
    """
    Verify that an explicitly specified initial floor
    overrides the default minimum served floor.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 19},
        heuristic="nearest_request_heuristic",
        initial_floor=10
    )

    assert elevator.current_floor == 10


def test_single_served_floor():
    """
    Verify that an elevator serving only one floor
    starts there and cannot move in either direction.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={7},
        heuristic="nearest_request_heuristic"
    )

    assert elevator.current_floor == 7

    elevator.set_direction(Elevator.UP)
    assert not elevator.move_one_floor()

    elevator.set_direction(Elevator.DOWN)
    assert not elevator.move_one_floor()


def test_served_floors_are_immutable():
    """
    Verify that the elevator retains an immutable
    copy of its service area.

    Changes to the original input set must not
    modify the elevator's served floors.
    """

    floors = {0, 5, 10}

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors=floors,
        heuristic="nearest_request_heuristic"
    )

    floors.add(20)

    assert elevator.served_floors == frozenset({0, 5, 10})
    assert isinstance(elevator.served_floors, frozenset)


# --------------------------------------------------------
# Service eligibility
# --------------------------------------------------------

@pytest.mark.parametrize(
    "source,destination,expected",
    [
        (0, 10, True),
        (10, 0, True),
        (0, 5, False),
        (5, 10, False),
        (5, 6, False),
    ]
)
def test_can_serve(source, destination, expected):
    """
    Verify that an elevator can serve a passenger only
    when both the source and destination are served floors.

    The elevator serves floors 0, 10, and 20.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic"
    )

    passenger = Passenger("P1", source, destination, 0)

    assert elevator.can_serve(passenger) is expected


# --------------------------------------------------------
# Express elevator movement
# --------------------------------------------------------

def test_express_passes_through_unserved_floors():
    """
    Verify that an express elevator can travel through
    floors that are not part of its service area.

    The elevator serves floors 0, 10, and 20 but must
    physically pass through floors 1 through 9.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic"
    )

    elevator.set_direction(Elevator.UP)

    for floor in range(1, 11):
        assert elevator.move_one_floor()
        assert elevator.current_floor == floor


def test_express_cannot_pickup_at_unserved_floor():
    """
    Verify that an express elevator cannot pick up
    passengers at floors it does not serve.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic"
    )

    elevator.set_direction(Elevator.UP)

    assert not elevator.pickup_passengers(5, 0)
    assert elevator.waiting_passenger_count() == 0


def test_express_cannot_dropoff_at_unserved_floor():
    """
    Verify that an express elevator cannot drop off
    passengers at unserved floors.

    A passenger travelling from floor 0 to floor 10
    must remain onboard while passing floor 5.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic"
    )

    passenger = Passenger("P1", 0, 10, 0)

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    assert not elevator.dropoff_passengers(5, 5)
    assert passenger.is_onboard

    assert list(
        elevator.dropoff_passengers(10, 10)
    ) == [passenger]

    assert passenger.is_completed


def test_express_rejects_unserved_pickup_and_destination():
    """
    Verify that passengers can only be assigned
    when both endpoints are served.

    The elevator serves floors 0, 10, and 20.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic"
    )

    # Pickup floor 5 is not served.
    with pytest.raises(
        ValueError,
        match="Source floor not served"
    ):
        elevator.add_waiting_passenger(
            Passenger("P1", 5, 10, 0)
        )

    # Destination floor 5 is not served.
    with pytest.raises(
        ValueError,
        match="Destination floor not served"
    ):
        elevator.add_waiting_passenger(
            Passenger("P2", 0, 5, 0)
        )


# --------------------------------------------------------
# Zoned elevator movement boundaries
# --------------------------------------------------------

def test_zoned_movement_boundaries():
    """
    Verify that an elevator cannot move outside
    the range defined by its minimum and maximum
    served floors.

    The elevator serves floors 10, 15, and 20.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={10, 15, 20},
        heuristic="nearest_request_heuristic"
    )

    # Default initial position is the minimum served floor.
    assert elevator.current_floor == 10

    # Cannot move below floor 10.
    elevator.set_direction(Elevator.DOWN)
    assert not elevator.move_one_floor()

    # Move upward from floor 10 to floor 20.
    elevator.set_direction(Elevator.UP)

    for _ in range(10):
        assert elevator.move_one_floor()

    assert elevator.current_floor == 20

    # Cannot move above floor 20.
    assert not elevator.move_one_floor()
