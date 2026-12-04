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

    The real direction heuristic is replaced with a mock.
    This allows tests to control direction selection without
    depending on the heuristic implementation.

    The default mocked direction is IDLE.
    """

    elevator = Elevator(
        elevator_id=0,
        capacity=4,
        num_floors=20,
        heuristic="nearest_request_heuristic"
    )

    elevator.heuristic = Mock()
    elevator.heuristic.compute_direction.return_value = Elevator.IDLE

    return elevator


@pytest.fixture
def passenger():
    """
    Create a passenger requesting travel from floor 0 to 5
    at simulation time zero.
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
    Verify that an elevator is initialized correctly.

    An elevator should:
      - Start at floor zero.
      - Start in the IDLE state.
      - Have no waiting or onboard passengers.
      - Have its full capacity available.
    """

    assert elevator.id == 0
    assert elevator.capacity == 4
    assert elevator.num_floors == 20

    assert elevator.current_floor == 0
    assert elevator.direction == Elevator.IDLE

    assert not elevator.has_waiting_passengers()
    assert not elevator.has_onboard_passengers()

    assert elevator.available_capacity() == 4


def test_custom_initial_floor():
    """
    Verify that an elevator can start at a valid
    floor other than zero.
    """

    elevator = Elevator(
        elevator_id=1,
        capacity=4,
        num_floors=20,
        heuristic="nearest_request_heuristic",
        initial_floor=10
    )

    assert elevator.current_floor == 10
    assert elevator.direction == Elevator.IDLE


@pytest.mark.parametrize(
    "capacity,num_floors,initial_floor",
    [
        (0, 20, 0),
        (-1, 20, 0),
        (4, 0, 0),
        (4, -1, 0),
        (4, 20, -1),
        (4, 20, 20),
    ]
)
def test_invalid_initialization(
    capacity,
    num_floors,
    initial_floor
):
    """
    Verify that invalid elevator configurations
    raise ValueError.

    Invalid configurations include:
      - Zero or negative capacity.
      - Zero or negative number of floors.
      - Initial floor outside building boundaries.
    """

    with pytest.raises(ValueError):
        Elevator(
            elevator_id=0,
            capacity=capacity,
            num_floors=num_floors,
            heuristic="nearest_request_heuristic",
            initial_floor=initial_floor
        )


def test_invalid_heuristic():
    """
    Verify that an unknown direction heuristic is rejected
    during elevator initialization.
    """

    with pytest.raises(
        ValueError,
        match="Must specify valid heuristic"
    ):
        Elevator(
            elevator_id=0,
            capacity=4,
            num_floors=20,
            heuristic="invalid_heuristic"
        )


# --------------------------------------------------------
# Passenger assignment
# --------------------------------------------------------

def test_add_waiting_up(elevator, passenger):
    """
    Verify that an upward-travelling passenger is added
    to the waiting_up collection at the pickup floor.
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
    Verify that a downward-travelling passenger is added
    to the waiting_down collection.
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
    Verify that passengers waiting at different floors
    and travelling in different directions are counted
    correctly.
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
    Verify that a passenger whose source floor is outside
    the building cannot be assigned to the elevator.
    """

    passenger = Passenger("P1", 20, 5, 0)

    with pytest.raises(
        ValueError,
        match="Invalid source floor"
    ):
        elevator.add_waiting_passenger(passenger)


def test_invalid_destination_floor(elevator):
    """
    Verify that a passenger whose destination is outside
    the building cannot be assigned to the elevator.
    """

    passenger = Passenger("P1", 0, 20, 0)

    with pytest.raises(
        ValueError,
        match="Invalid destination floor"
    ):
        elevator.add_waiting_passenger(passenger)


def test_add_already_boarded_passenger(elevator, passenger):
    """
    Verify that a passenger who has already boarded
    cannot be added to the waiting collection.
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
    Verify that available capacity decreases as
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
    Verify that onboard passengers are counted by
    destination floor and travel direction.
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
    Verify that the elevator accepts all three
    supported direction values.
    """

    elevator.set_direction(direction)

    assert elevator.direction == direction


@pytest.mark.parametrize(
    "direction",
    [-2, 2, 10]
)
def test_invalid_direction(elevator, direction):
    """
    Verify that invalid direction values are rejected
    without modifying the current direction.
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
    Verify that an IDLE elevator does not move.
    """

    elevator.set_direction(Elevator.IDLE)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 0


def test_upper_boundary(elevator):
    """
    Verify that the elevator cannot move above
    the highest floor.
    """

    elevator.current_floor = 19
    elevator.set_direction(Elevator.UP)

    assert not elevator.move_one_floor()
    assert elevator.current_floor == 19


def test_lower_boundary(elevator):
    """
    Verify that the elevator cannot move below
    the lowest floor.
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

    Boarding should:
      - Remove the passenger from the waiting queue.
      - Record the pickup time.
      - Add the passenger to the travelling queue.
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
    Verify that downward passengers are boarded
    into the travelling_down collection.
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
    Verify that the elevator cannot board more
    passengers than its capacity.

    Remaining passengers must stay in the waiting queue.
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
    Verify that an elevator already at full capacity
    cannot board additional passengers.
    """

    passengers = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(5)
    ]

    for passenger in passengers:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)

    elevator.pickup_passengers(0, 0)

    # The fifth passenger must remain waiting.
    boarded = elevator.pickup_passengers(0, 1)

    assert len(boarded) == 0
    assert elevator.waiting_passenger_count() == 1


def test_pickup_wrong_direction(elevator):
    """
    Verify that an elevator travelling UP does not
    board passengers who want to travel DOWN.
    """

    passenger = Passenger("P1", 10, 2, 0)

    elevator.add_waiting_passenger(passenger)
    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(10, 0)

    assert len(boarded) == 0
    assert passenger.is_waiting


def test_pickup_idle(elevator, passenger):
    """
    Verify that an IDLE elevator cannot pick up passengers.
    """

    elevator.add_waiting_passenger(passenger)

    with pytest.raises(ValueError):
        elevator.pickup_passengers(0, 0)


def test_pickup_empty_floor(elevator):
    """
    Verify that attempting pickup at a floor without
    waiting passengers returns an empty collection.
    """

    elevator.set_direction(Elevator.UP)

    boarded = elevator.pickup_passengers(5, 0)

    assert len(boarded) == 0


# --------------------------------------------------------
# Passenger dropoff
# --------------------------------------------------------

def test_dropoff(elevator, passenger):
    """
    Verify that a passenger exits at their destination.

    Dropoff should:
      - Record the dropoff time.
      - Mark the passenger as completed.
      - Remove the passenger from the travelling collection.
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
    Verify that a passenger remains onboard when
    the elevator is not at their destination.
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
    when passengers exit the elevator.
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
    Verify that update() calls the heuristic when
    no passengers are onboard.

    The mock forces the elevator to travel UP.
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
    Verify that the elevator remains stationary when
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
    Verify that boarding passengers consumes a time step.

    The elevator should remain at the current floor
    when a passenger boards.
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
    Verify that the heuristic is not consulted while
    passengers remain onboard.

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

    # Place the elevator at the passenger's destination.
    elevator.current_floor = 5

    event = elevator.update(10)

    assert list(event["dropped_off"]) == [passenger]

    assert passenger.is_completed
    assert elevator.current_floor == 5
    assert event["moved"] is False


def test_update_dropoff_before_pickup(elevator):
    """
    Verify that dropoff occurs before pickup.

    A passenger exiting at a floor should free capacity
    for waiting passengers at that same floor.
    """

    # Fill the elevator with passengers travelling to floor 5.
    onboard = [
        Passenger(f"P{i}", 0, 5, 0)
        for i in range(4)
    ]

    for passenger in onboard:
        elevator.add_waiting_passenger(passenger)

    elevator.set_direction(Elevator.UP)
    elevator.pickup_passengers(0, 0)

    assert elevator.available_capacity() == 0

    # Add a new passenger waiting at floor 5.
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
    Verify that the elevator can change direction
    according to successive heuristic decisions.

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
    Verify that the elevator's string representation
    includes its ID, floor, direction, and occupancy.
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
