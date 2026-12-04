
import pytest

from src.passenger import Passenger


# --------------------------------------------------------
# Passenger initialization
# --------------------------------------------------------

def test_passenger_initialization():
    """
    Verify that a passenger is initialized correctly.

    A newly created passenger should:
      - Store the request information.
      - Have no pickup or dropoff timestamp.
      - Be in the WAITING state.
    """

    passenger = Passenger(
        passenger_id="P1",
        source=2,
        destination=8,
        request_time=10
    )

    assert passenger.id == "P1"
    assert passenger.source == 2
    assert passenger.destination == 8
    assert passenger.request_time == 10

    assert passenger.pickup_time is None
    assert passenger.dropoff_time is None

    assert passenger.is_waiting
    assert not passenger.is_onboard
    assert not passenger.is_completed


# --------------------------------------------------------
# Passenger initialization validation
# --------------------------------------------------------

@pytest.mark.parametrize(
    "source,destination",
    [
        (0, 0),
        (5, 5),
        (10, 10),
    ]
)
def test_source_equals_destination(source, destination):
    """
    Verify that a passenger cannot request transportation
    to the same floor.
    """

    with pytest.raises(
        ValueError,
        match="Source and destination cannot be the same"
    ):
        Passenger("P1", source, destination, 0)


@pytest.mark.parametrize(
    "source,destination",
    [
        (-1, 5),
        (5, -1),
        (-1, -2),
    ]
)
def test_negative_floors(source, destination):
    """
    Verify that negative source or destination floors
    are rejected.
    """

    with pytest.raises(
        ValueError,
        match="Floor numbers cannot be negative"
    ):
        Passenger("P1", source, destination, 0)


@pytest.mark.parametrize(
    "request_time",
    [-1, -5, -100]
)
def test_negative_request_time(request_time):
    """
    Verify that passenger requests cannot occur
    before simulation time zero.
    """

    with pytest.raises(
        ValueError,
        match="Request time cannot be negative"
    ):
        Passenger("P1", 0, 5, request_time)


def test_zero_request_time():
    """
    Verify that a request at simulation time zero
    is valid.
    """

    passenger = Passenger("P1", 0, 5, 0)

    assert passenger.request_time == 0


# --------------------------------------------------------
# Passenger direction
# --------------------------------------------------------

@pytest.mark.parametrize(
    "source,destination,expected_direction",
    [
        (0, 5, Passenger.UP),
        (3, 10, Passenger.UP),
        (10, 2, Passenger.DOWN),
        (5, 0, Passenger.DOWN),
    ]
)
def test_passenger_direction(
    source,
    destination,
    expected_direction
):
    """
    Verify that passenger direction is determined
    correctly from source and destination floors.
    """

    passenger = Passenger(
        "P1",
        source,
        destination,
        0
    )

    assert passenger.direction == expected_direction


# --------------------------------------------------------
# Passenger boarding
# --------------------------------------------------------

def test_passenger_board():
    """
    Verify that boarding:
      - Records the pickup time.
      - Changes the passenger state from WAITING to ONBOARD.
      - Does not mark the trip as completed.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)

    assert passenger.pickup_time == 15

    assert not passenger.is_waiting
    assert passenger.is_onboard
    assert not passenger.is_completed


def test_immediate_boarding():
    """
    Verify that a passenger can board at the same
    simulation time as their request.

    In this case, waiting time should be zero.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(10)

    assert passenger.pickup_time == 10
    assert passenger.wait_time == 0


def test_board_before_request_time():
    """
    Verify that boarding before the request time
    raises an exception.

    The passenger must remain in the WAITING state.
    """

    passenger = Passenger("P1", 0, 5, 10)

    with pytest.raises(
        ValueError,
        match="Cannot board before request time"
    ):
        passenger.board(9)

    assert passenger.pickup_time is None
    assert passenger.is_waiting


def test_board_twice():
    """
    Verify that a passenger cannot board more than once.

    The original pickup timestamp must remain unchanged.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(12)

    with pytest.raises(
        ValueError,
        match="Passenger has already boarded"
    ):
        passenger.board(15)

    assert passenger.pickup_time == 12


# --------------------------------------------------------
# Passenger dropoff
# --------------------------------------------------------

def test_passenger_dropoff():
    """
    Verify that dropoff:
      - Records the dropoff timestamp.
      - Changes the passenger state to COMPLETED.
      - Removes the passenger from the ONBOARD state.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(12)
    passenger.dropoff(20)

    assert passenger.dropoff_time == 20

    assert not passenger.is_waiting
    assert not passenger.is_onboard
    assert passenger.is_completed


def test_dropoff_before_boarding():
    """
    Verify that a passenger cannot be dropped off
    before boarding an elevator.
    """

    passenger = Passenger("P1", 0, 5, 10)

    with pytest.raises(
        ValueError,
        match="Passenger has not boarded"
    ):
        passenger.dropoff(15)

    assert passenger.dropoff_time is None
    assert passenger.is_waiting


def test_dropoff_before_pickup_time():
    """
    Verify that dropoff cannot occur before pickup.

    The passenger should remain onboard after
    the rejected dropoff attempt.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)

    with pytest.raises(
        ValueError,
        match="Invalid dropoff time"
    ):
        passenger.dropoff(14)

    assert passenger.dropoff_time is None
    assert passenger.is_onboard


def test_dropoff_twice():
    """
    Verify that a completed passenger cannot be
    dropped off a second time.

    The original dropoff timestamp must be preserved.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(12)
    passenger.dropoff(20)

    with pytest.raises(
        ValueError,
        match="Passenger already dropped off"
    ):
        passenger.dropoff(25)

    assert passenger.dropoff_time == 20


def test_dropoff_at_pickup_time():
    """
    Verify the current implementation permits dropoff
    at the same time as pickup.

    This produces zero travel time.

    Although a physical elevator normally requires
    time to travel between floors, the Passenger class
    allows equal pickup and dropoff timestamps.
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)
    passenger.dropoff(15)

    assert passenger.travel_time == 0
    assert passenger.is_completed


# --------------------------------------------------------
# Passenger timing statistics
# --------------------------------------------------------

def test_wait_time_before_boarding():
    """
    Waiting time is undefined until the passenger boards.
    """

    passenger = Passenger("P1", 0, 5, 10)

    assert passenger.wait_time is None


def test_wait_time_after_boarding():
    """
    Verify waiting time is calculated as:

        pickup_time - request_time
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(17)

    assert passenger.wait_time == 7


def test_travel_time_before_dropoff():
    """
    Travel time is undefined until the trip is completed.
    """

    passenger = Passenger("P1", 0, 5, 10)

    assert passenger.travel_time is None

    passenger.board(15)

    assert passenger.travel_time is None


def test_travel_time_after_dropoff():
    """
    Verify travel time is calculated as:

        dropoff_time - pickup_time
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)
    passenger.dropoff(25)

    assert passenger.travel_time == 10


def test_total_time_before_completion():
    """
    Total trip time is undefined until the passenger
    reaches their destination.
    """

    passenger = Passenger("P1", 0, 5, 10)

    assert passenger.total_time is None

    passenger.board(15)

    assert passenger.total_time is None


def test_total_time_after_completion():
    """
    Verify total time is calculated as:

        dropoff_time - request_time
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)
    passenger.dropoff(30)

    assert passenger.total_time == 20


def test_total_time_consistency():
    """
    Verify the fundamental passenger timing relationship:

        total_time = wait_time + travel_time
    """

    passenger = Passenger("P1", 0, 5, 10)

    passenger.board(15)
    passenger.dropoff(25)

    assert passenger.wait_time == 5
    assert passenger.travel_time == 10
    assert passenger.total_time == 15

    assert (
        passenger.total_time
        == passenger.wait_time + passenger.travel_time
    )


# --------------------------------------------------------
# Passenger lifecycle
# --------------------------------------------------------

def test_passenger_lifecycle():
    """
    Verify the complete passenger lifecycle:

        WAITING -> ONBOARD -> COMPLETED

    Exactly one lifecycle state should be active
    at each stage.
    """

    passenger = Passenger("P1", 0, 5, 10)

    # Initial state: WAITING.
    assert passenger.is_waiting
    assert not passenger.is_onboard
    assert not passenger.is_completed

    # After boarding: ONBOARD.
    passenger.board(15)

    assert not passenger.is_waiting
    assert passenger.is_onboard
    assert not passenger.is_completed

    # After dropoff: COMPLETED.
    passenger.dropoff(25)

    assert not passenger.is_waiting
    assert not passenger.is_onboard
    assert passenger.is_completed


# --------------------------------------------------------
# Passenger representation
# --------------------------------------------------------

def test_passenger_repr():
    """
    Verify that the string representation contains
    the passenger ID, source, and destination.
    """

    passenger = Passenger("P1", 2, 8, 10)

    assert repr(passenger) == (
        "Passenger(id=P1, source=2, destination=8)"
    )
