from unittest.mock import Mock

import pytest

from src.elevator import Elevator
from src.passenger import Passenger


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevator():
    """
    Create a fresh elevator serving floors 0 through 19.

    Mock the direction heuristic so tests can control
    elevator movement independently.
    """
    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors=range(20),
        heuristic="nearest_request_heuristic",
        initial_floor=0,
    )
    e.heuristic = Mock()
    e.heuristic.compute_direction.return_value = Elevator.IDLE
    return e


@pytest.fixture
def passenger():
    """Create a passenger travelling upward from 0 to 5."""
    return Passenger("P1", 0, 5, 0)


def make_passenger(pid, source, destination, time=0):
    """Construct a passenger with the supplied trip details."""
    return Passenger(pid, source, destination, time)


def board_at(elevator, passengers, floor, direction, time=0):
    """
    Assign and board passengers at a specified floor.

    Returns the deque of boarded passengers.
    """
    for p in passengers:
        elevator.add_waiting_passenger(p)

    elevator.set_direction(direction)
    return elevator.pickup_passengers(floor, time)


# ========================================================
# Initialization
# ========================================================

def test_initialization(elevator):
    """Verify initial configuration and empty state."""
    assert elevator.id == 0
    assert elevator.capacity == 4
    assert elevator.served_floors == frozenset(range(20))
    assert elevator.initial_floor == 0
    assert elevator.current_floor == 0
    assert elevator.direction == Elevator.IDLE
    assert elevator.available_capacity() == 4
    assert not elevator.has_waiting_passengers()
    assert not elevator.has_onboard_passengers()


def test_custom_initial_floor():
    """Verify explicitly configured initial position."""
    e = Elevator(
        elevator_id=1,
        capacity=4,
        served_floors=range(20),
        heuristic="nearest_request_heuristic",
        initial_floor=10,
    )
    assert e.initial_floor == 10
    assert e.current_floor == 10
    assert e.direction == Elevator.IDLE


def test_default_initial_floor():
    """Default starting floor is the lowest served floor."""
    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={5, 10, 15},
        heuristic="nearest_request_heuristic",
    )
    assert e.initial_floor == 5
    assert e.current_floor == 5


@pytest.mark.parametrize(
    "capacity,floors,initial,error",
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
    ],
)
def test_invalid_initialization(capacity, floors, initial, error):
    """Reject invalid capacities, service floors, and positions."""
    with pytest.raises(ValueError, match=error):
        Elevator(
            elevator_id=0,
            capacity=capacity,
            served_floors=floors,
            heuristic="nearest_request_heuristic",
            initial_floor=initial,
        )


def test_invalid_heuristic():
    """Reject an unknown direction-selection heuristic."""
    with pytest.raises(ValueError, match="Must specify valid heuristic"):
        Elevator(
            elevator_id=0,
            capacity=4,
            served_floors=range(20),
            heuristic="invalid_heuristic",
        )


def test_served_floors_immutable():
    """Elevator service configuration is an immutable copy."""
    floors = {0, 5, 10}

    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors=floors,
        heuristic="nearest_request_heuristic",
    )

    floors.add(20)

    assert e.served_floors == frozenset({0, 5, 10})
    assert isinstance(e.served_floors, frozenset)


# ========================================================
# Floor eligibility
# ========================================================

@pytest.mark.parametrize(
    "source,destination,expected",
    [
        (0, 10, True),
        (10, 0, True),
        (0, 5, False),
        (5, 10, False),
        (5, 6, False),
    ],
)
def test_can_serve(source, destination, expected):
    """Both journey endpoints must be served."""
    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic",
    )

    p = make_passenger("P1", source, destination)

    assert e.can_serve(p) is expected


# ========================================================
# Passenger assignment
# ========================================================

def test_add_waiting_up(elevator, passenger):
    """Upward passengers enter waiting_up."""
    elevator.add_waiting_passenger(passenger)

    assert elevator.waiting_passenger_count() == 1
    assert elevator.waiting_passenger_count(
        floor=0, direction=Elevator.UP
    ) == 1
    assert elevator.waiting_passenger_count(
        direction=Elevator.DOWN
    ) == 0


def test_add_waiting_down(elevator):
    """Downward passengers enter waiting_down."""
    p = make_passenger("P1", 10, 2)
    elevator.add_waiting_passenger(p)

    assert elevator.waiting_passenger_count(
        floor=10, direction=Elevator.DOWN
    ) == 1
    assert elevator.waiting_passenger_count(
        direction=Elevator.UP
    ) == 0


def test_multiple_waiting_passengers(elevator):
    """Count passengers across floors and directions."""
    passengers = [
        make_passenger("P1", 0, 5),
        make_passenger("P2", 0, 8),
        make_passenger("P3", 10, 2),
        make_passenger("P4", 15, 5),
    ]

    for p in passengers:
        elevator.add_waiting_passenger(p)

    assert elevator.waiting_passenger_count() == 4
    assert elevator.waiting_passenger_count(
        direction=Elevator.UP
    ) == 2
    assert elevator.waiting_passenger_count(
        direction=Elevator.DOWN
    ) == 2
    assert elevator.waiting_passenger_count(
        floor=0
    ) == 2
    assert elevator.waiting_passenger_count(
        direction=Elevator.IDLE
    ) == 4


def test_invalid_source_floor(elevator):
    """Reject pickups outside the service area."""
    p = make_passenger("P1", 20, 5)

    with pytest.raises(ValueError, match="Source floor not served"):
        elevator.add_waiting_passenger(p)


def test_invalid_destination_floor(elevator):
    """Reject destinations outside the service area."""
    p = make_passenger("P1", 0, 20)

    with pytest.raises(ValueError, match="Destination floor not served"):
        elevator.add_waiting_passenger(p)


def test_add_already_boarded_passenger(elevator, passenger):
    """Only passengers in the waiting state may be assigned."""
    passenger.board(0)

    with pytest.raises(ValueError, match="Passenger is not waiting"):
        elevator.add_waiting_passenger(passenger)


# ========================================================
# Passenger counts and capacity
# ========================================================

def test_initial_capacity(elevator):
    """An empty elevator has full available capacity."""
    assert elevator.available_capacity() == 4


def test_capacity_after_boarding(elevator):
    """Boarding reduces available capacity."""
    passengers = [
        make_passenger(f"P{i}", 0, 5)
        for i in range(3)
    ]

    board_at(elevator, passengers, 0, Elevator.UP)

    assert elevator.travelling_passenger_count() == 3
    assert elevator.available_capacity() == 1


def test_travelling_passenger_counts(elevator):
    """Count onboard passengers by floor and direction."""
    passengers = [
        make_passenger("P1", 0, 5),
        make_passenger("P2", 0, 5),
        make_passenger("P3", 0, 8),
    ]

    board_at(elevator, passengers, 0, Elevator.UP)

    assert elevator.travelling_passenger_count() == 3
    assert elevator.travelling_passenger_count(
        floor=5, direction=Elevator.UP
    ) == 2
    assert elevator.travelling_passenger_count(
        floor=8, direction=Elevator.UP
    ) == 1
    assert elevator.travelling_passenger_count(
        direction=Elevator.DOWN
    ) == 0
    assert elevator.travelling_passenger_count(
        direction=Elevator.IDLE
    ) == 3


def test_travelling_down_count(elevator):
    """Count passengers travelling downward."""
    p = make_passenger("P1", 10, 2)
    board_at(elevator, [p], 10, Elevator.DOWN)

    assert elevator.travelling_passenger_count(
        floor=2, direction=Elevator.DOWN
    ) == 1


def test_invalid_count_direction(elevator):
    """Reject invalid direction filters."""
    with pytest.raises(ValueError, match="Invalid direction"):
        elevator.waiting_passenger_count(direction=5)

    with pytest.raises(ValueError, match="Invalid direction"):
        elevator.travelling_passenger_count(direction=5)


# ========================================================
# Direction control
# ========================================================

@pytest.mark.parametrize(
    "direction",
    [Elevator.IDLE, Elevator.UP, Elevator.DOWN],
)
def test_set_direction(elevator, direction):
    """Accept the three supported elevator directions."""
    elevator.set_direction(direction)
    assert elevator.direction == direction


@pytest.mark.parametrize("direction", [-2, 2, 10])
def test_invalid_direction(elevator, direction):
    """Invalid direction must not change current direction."""
    elevator.set_direction(Elevator.UP)

    with pytest.raises(ValueError, match="Invalid elevator direction"):
        elevator.set_direction(direction)

    assert elevator.direction == Elevator.UP


# ========================================================
# Elevator movement
# ========================================================

def test_move_up(elevator):
    """Move upward exactly one floor per call."""
    elevator.set_direction(Elevator.UP)

    assert elevator.move_one_floor()
    assert elevator.current_floor == 1

    assert elevator.move_one_floor()
    assert elevator.current_floor == 2


def test_move_down(elevator):
    """Move downward exactly one floor per call."""
    elevator.current_floor = 10
    elevator.set_direction(Elevator.DOWN)

    assert elevator.move_one_floor()
    assert elevator.current_floor == 9

    assert elevator.move_one_floor()
    assert elevator.current_floor == 8


def test_move_idle(elevator):
    """An idle elevator must remain stationary."""
    elevator.set_direction(Elevator.IDLE)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 0


def test_upper_boundary(elevator):
    """Movement cannot exceed the maximum served floor."""
    elevator.current_floor = 19
    elevator.set_direction(Elevator.UP)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 19


def test_lower_boundary(elevator):
    """Movement cannot go below the minimum served floor."""
    elevator.current_floor = 0
    elevator.set_direction(Elevator.DOWN)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 0


def test_single_served_floor():
    """A single-floor elevator cannot move."""
    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={7},
        heuristic="nearest_request_heuristic",
    )

    assert e.current_floor == 7

    e.set_direction(Elevator.UP)
    assert not e.move_one_floor()

    e.set_direction(Elevator.DOWN)
    assert not e.move_one_floor()


# ========================================================
# Passenger pickup
# ========================================================

def test_pickup_up(elevator, passenger):
    """Board an upward passenger and record pickup time."""
    boarded = board_at(
        elevator, [passenger], 0, Elevator.UP, time=2
    )

    assert list(boarded) == [passenger]
    assert passenger.pickup_time == 2
    assert passenger.is_onboard
    assert elevator.waiting_passenger_count() == 0
    assert elevator.travelling_passenger_count() == 1


def test_pickup_down(elevator):
    """Board a downward passenger."""
    p = make_passenger("P1", 10, 2)

    boarded = board_at(
        elevator, [p], 10, Elevator.DOWN, time=2
    )

    assert list(boarded) == [p]
    assert elevator.travelling_passenger_count(
        direction=Elevator.DOWN
    ) == 1


def test_pickup_capacity_limit(elevator):
    """Board no more than capacity, preserving FIFO order."""
    passengers = [
        make_passenger(f"P{i}", 0, 5)
        for i in range(6)
    ]

    boarded = board_at(
        elevator, passengers, 0, Elevator.UP
    )

    assert list(boarded) == passengers[:4]
    assert elevator.travelling_passenger_count() == 4
    assert elevator.waiting_passenger_count() == 2
    assert elevator.available_capacity() == 0


def test_pickup_full_elevator(elevator):
    """A full elevator cannot board another passenger."""
    passengers = [
        make_passenger(f"P{i}", 0, 5)
        for i in range(5)
    ]

    board_at(elevator, passengers, 0, Elevator.UP)

    boarded = elevator.pickup_passengers(0, 1)

    assert not boarded
    assert elevator.waiting_passenger_count() == 1


def test_pickup_wrong_direction(elevator):
    """Do not board passengers travelling opposite the elevator."""
    p = make_passenger("P1", 10, 2)

    elevator.add_waiting_passenger(p)
    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(10, 0)

    assert not boarded
    assert p.is_waiting


def test_pickup_idle(elevator, passenger):
    """An idle elevator cannot perform pickup."""
    elevator.add_waiting_passenger(passenger)

    with pytest.raises(ValueError, match="not idle"):
        elevator.pickup_passengers(0, 0)


def test_pickup_empty_floor(elevator):
    """Picking up at an empty floor returns no passengers."""
    elevator.set_direction(Elevator.UP)

    assert not elevator.pickup_passengers(5, 0)


# ========================================================
# Passenger dropoff
# ========================================================

def test_dropoff(elevator, passenger):
    """Drop off a passenger and record completion time."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    dropped = elevator.dropoff_passengers(5, 10)

    assert list(dropped) == [passenger]
    assert passenger.dropoff_time == 10
    assert passenger.is_completed
    assert elevator.travelling_passenger_count() == 0


def test_dropoff_multiple_passengers(elevator):
    """Drop off everyone sharing the same destination."""
    passengers = [
        make_passenger(f"P{i}", 0, 5)
        for i in range(3)
    ]

    board_at(elevator, passengers, 0, Elevator.UP)

    dropped = elevator.dropoff_passengers(5, 10)

    assert list(dropped) == passengers
    assert all(p.is_completed for p in passengers)


def test_dropoff_wrong_floor(elevator, passenger):
    """Passengers remain onboard until their destination."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    dropped = elevator.dropoff_passengers(3, 5)

    assert not dropped
    assert passenger.is_onboard
    assert elevator.travelling_passenger_count() == 1


def test_capacity_restored_after_dropoff(elevator, passenger):
    """Passenger dropoff restores available capacity."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    assert elevator.available_capacity() == 3

    elevator.dropoff_passengers(5, 10)

    assert elevator.available_capacity() == 4


# ========================================================
# Elevator update
# ========================================================

def test_update_uses_heuristic(elevator):
    """An empty elevator consults its direction heuristic."""
    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(0)

    elevator.heuristic.compute_direction.assert_called_once_with()

    assert elevator.direction == Elevator.UP
    assert elevator.current_floor == 1
    assert event["moved"] is True
    assert event["floor"] == 1


def test_update_idle(elevator):
    """An idle elevator remains stationary."""
    elevator.heuristic.compute_direction.return_value = Elevator.IDLE

    event = elevator.update(0)

    assert elevator.current_floor == 0
    assert elevator.direction == Elevator.IDLE
    assert event["moved"] is False
    assert not event["boarded"]
    assert not event["dropped_off"]


def test_update_boarding_prevents_movement(elevator, passenger):
    """Boarding consumes the current simulation time step."""
    elevator.add_waiting_passenger(passenger)
    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(0)

    assert list(event["boarded"]) == [passenger]
    assert elevator.current_floor == 0
    assert event["moved"] is False
    assert passenger.is_onboard


def test_update_does_not_call_heuristic_when_onboard(
    elevator, passenger
):
    """Preserve direction while passengers remain onboard."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    elevator.heuristic.compute_direction.reset_mock()

    event = elevator.update(1)

    elevator.heuristic.compute_direction.assert_not_called()

    assert elevator.direction == Elevator.UP
    assert elevator.current_floor == 1
    assert event["moved"] is True


def test_update_dropoff_prevents_movement(elevator, passenger):
    """Dropoff consumes a time step."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    elevator.current_floor = 5

    event = elevator.update(10)

    assert list(event["dropped_off"]) == [passenger]
    assert passenger.is_completed
    assert elevator.current_floor == 5
    assert event["moved"] is False


def test_update_dropoff_before_pickup(elevator):
    """Dropoffs free capacity for pickups at the same floor."""
    onboard = [
        make_passenger(f"P{i}", 0, 5)
        for i in range(4)
    ]

    board_at(elevator, onboard, 0, Elevator.UP)

    assert elevator.available_capacity() == 0

    waiting = make_passenger("P5", 5, 10)
    elevator.add_waiting_passenger(waiting)

    elevator.current_floor = 5
    elevator.heuristic.compute_direction.return_value = Elevator.UP

    event = elevator.update(10)

    assert len(event["dropped_off"]) == 4
    assert list(event["boarded"]) == [waiting]
    assert waiting.is_onboard
    assert elevator.travelling_passenger_count() == 1
    assert elevator.current_floor == 5


def test_update_direction_change(elevator):
    """The heuristic can change direction when the elevator is empty."""
    elevator.current_floor = 5

    elevator.heuristic.compute_direction.side_effect = [
        Elevator.UP,
        Elevator.DOWN,
        Elevator.IDLE,
    ]

    elevator.update(0)
    assert elevator.current_floor == 6
    assert elevator.direction == Elevator.UP

    elevator.update(1)
    assert elevator.current_floor == 5
    assert elevator.direction == Elevator.DOWN

    elevator.update(2)
    assert elevator.current_floor == 5
    assert elevator.direction == Elevator.IDLE

    assert elevator.heuristic.compute_direction.call_count == 3


# ========================================================
# Elevator status
# ========================================================

def test_has_waiting_passengers(elevator, passenger):
    """Detect pending pickup requests."""
    assert not elevator.has_waiting_passengers()

    elevator.add_waiting_passenger(passenger)

    assert elevator.has_waiting_passengers()


def test_has_onboard_passengers(elevator, passenger):
    """Detect passengers currently onboard."""
    assert not elevator.has_onboard_passengers()

    board_at(elevator, [passenger], 0, Elevator.UP)

    assert elevator.has_onboard_passengers()


# ========================================================
# String representation
# ========================================================

def test_string_representation(elevator):
    """Verify the empty elevator's string representation."""
    assert str(elevator) == (
        "Elevator 0: floor=0, direction=0, passengers=0/4"
    )


def test_string_representation_with_passengers(
    elevator, passenger
):
    """Verify occupancy appears in the string representation."""
    board_at(elevator, [passenger], 0, Elevator.UP)

    assert str(elevator) == (
        "Elevator 0: floor=0, direction=1, passengers=1/4"
    )


# ========================================================
# Express elevators
# ========================================================

def make_express_elevator():
    """Create an elevator serving only floors 0, 10 and 20."""
    return Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic",
    )


def test_express_passes_through_unserved_floors():
    """Express elevators physically traverse unserved floors."""
    e = make_express_elevator()
    e.set_direction(Elevator.UP)

    for floor in range(1, 11):
        assert e.move_one_floor()
        assert e.current_floor == floor


def test_express_cannot_pickup_at_unserved_floor():
    """An express elevator cannot pick up at unserved floors."""
    e = make_express_elevator()
    e.set_direction(Elevator.UP)

    assert not e.pickup_passengers(5, 0)
    assert e.waiting_passenger_count() == 0


def test_express_cannot_dropoff_at_unserved_floor():
    """An express elevator cannot drop off at unserved floors."""
    e = make_express_elevator()
    p = make_passenger("P1", 0, 10)

    board_at(e, [p], 0, Elevator.UP)

    assert not e.dropoff_passengers(5, 5)
    assert p.is_onboard

    assert list(e.dropoff_passengers(10, 10)) == [p]
    assert p.is_completed


def test_express_rejects_unserved_pickup_and_destination():
    """Both journey endpoints must be served."""
    e = make_express_elevator()

    with pytest.raises(ValueError, match="Source floor not served"):
        e.add_waiting_passenger(
            make_passenger("P1", 5, 10)
        )

    with pytest.raises(ValueError, match="Destination floor not served"):
        e.add_waiting_passenger(
            make_passenger("P2", 0, 5)
        )


def test_zoned_movement_boundaries():
    """A zoned elevator cannot move outside its service bounds."""
    e = Elevator(
        elevator_id=0,
        capacity=4,
        served_floors={10, 15, 20},
        heuristic="nearest_request_heuristic",
    )

    assert e.current_floor == 10

    e.set_direction(Elevator.DOWN)
    assert not e.move_one_floor()

    e.set_direction(Elevator.UP)

    for _ in range(10):
        assert e.move_one_floor()

    assert e.current_floor == 20
    assert not e.move_one_floor()


# ========================================================
# Elevator reset
# ========================================================

def test_reset_restores_initial_position_and_direction(elevator):
    """
    Reset must restore the configured starting floor
    and return the elevator to the IDLE state.
    """
    elevator.current_floor = 12
    elevator.set_direction(Elevator.DOWN)

    elevator.reset()

    assert elevator.current_floor == elevator.initial_floor == 0
    assert elevator.direction == Elevator.IDLE


def test_reset_clears_all_passenger_collections(elevator):
    """
    Reset must clear waiting and onboard passengers
    in both travel directions.

    It must create fresh PassengerCollection instances.
    """
    waiting_up = make_passenger("WU", 2, 8)
    waiting_down = make_passenger("WD", 15, 3)
    onboard_up = make_passenger("OU", 0, 10)
    onboard_down = make_passenger("OD", 19, 5)

    for p in (
        waiting_up,
        waiting_down,
        onboard_up,
        onboard_down,
    ):
        elevator.add_waiting_passenger(p)

    elevator.set_direction(Elevator.UP)
    assert list(elevator.pickup_passengers(0, 0)) == [onboard_up]

    elevator.set_direction(Elevator.DOWN)
    assert list(elevator.pickup_passengers(19, 0)) == [onboard_down]

    assert elevator.waiting_passenger_count() == 2
    assert elevator.travelling_passenger_count() == 2

    old_collections = (
        elevator.waiting_up,
        elevator.waiting_down,
        elevator.travelling_up,
        elevator.travelling_down,
    )

    elevator.reset()

    assert elevator.waiting_passenger_count() == 0
    assert elevator.travelling_passenger_count() == 0
    assert not elevator.has_waiting_passengers()
    assert not elevator.has_onboard_passengers()
    assert elevator.available_capacity() == elevator.capacity

    new_collections = (
        elevator.waiting_up,
        elevator.waiting_down,
        elevator.travelling_up,
        elevator.travelling_down,
    )

    assert all(
        new is not old
        for new, old in zip(new_collections, old_collections)
    )

    assert all(collection.is_empty() for collection in new_collections)
    assert all(not collection.is_empty() for collection in old_collections)


def test_reset_preserves_configuration_and_heuristic(elevator):
    """
    Reset must preserve immutable configuration
    and retain the existing direction heuristic.
    """
    original_id = elevator.id
    original_capacity = elevator.capacity
    original_floors = elevator.served_floors
    original_heuristic = elevator.heuristic

    elevator.current_floor = 9

    elevator.reset()
    elevator.reset()

    assert elevator.id == original_id
    assert elevator.capacity == original_capacity
    assert elevator.served_floors is original_floors
    assert elevator.heuristic is original_heuristic
    assert elevator.current_floor == elevator.initial_floor
    assert elevator.direction == Elevator.IDLE


def test_reset_restores_nonzero_initial_floor():
    """
    Reset must restore the configured starting floor,
    even when it is not zero.
    """
    e = Elevator(
        elevator_id=3,
        capacity=2,
        served_floors={0, 10, 20},
        heuristic="nearest_request_heuristic",
        initial_floor=10,
    )

    e.current_floor = 19
    e.set_direction(Elevator.UP)

    e.reset()

    assert e.current_floor == 10
    assert e.direction == Elevator.IDLE
    assert e.available_capacity() == 2
