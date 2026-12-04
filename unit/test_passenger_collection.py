from collections import deque

import pytest

from src.passenger_collection import PassengerCollection


# --------------------------------------------------------
# Collection initialization
# --------------------------------------------------------

def test_initialization():
    """
    Verify that a newly created PassengerCollection is empty.

    An empty collection should:
      - Contain zero passengers.
      - Have no occupied floors.
      - Evaluate to False in a boolean expression.
    """

    collection = PassengerCollection()

    assert collection.is_empty()
    assert collection.count() == 0
    assert len(collection) == 0
    assert not collection
    assert collection.floors() == []


# --------------------------------------------------------
# Adding passengers
# --------------------------------------------------------

def test_add_single_passenger():
    """
    Verify that adding one passenger creates a queue
    at the specified floor.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")

    assert collection.count() == 1
    assert collection.count(5) == 1
    assert collection.floors() == [5]
    assert list(collection.get(5)) == ["P1"]


def test_add_multiple_passengers_same_floor():
    """
    Verify that multiple passengers can be added to
    the same floor.

    Passengers should retain their insertion order.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")

    assert collection.count(5) == 3
    assert collection.count() == 3

    assert list(collection.get(5)) == [
        "P1",
        "P2",
        "P3"
    ]


def test_add_passengers_different_floors():
    """
    Verify that passengers are organized into
    independent queues for different floors.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(2, "P2")
    collection.add(8, "P3")
    collection.add(5, "P4")

    assert collection.count() == 4

    assert collection.count(2) == 1
    assert collection.count(5) == 2
    assert collection.count(8) == 1

    assert collection.floors() == [2, 5, 8]


# --------------------------------------------------------
# pop_next()
# --------------------------------------------------------

def test_pop_next_fifo():
    """
    Verify that pop_next() removes passengers in
    First-In, First-Out order.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")

    assert collection.pop_next(5) == "P1"
    assert collection.pop_next(5) == "P2"
    assert collection.pop_next(5) == "P3"

    assert collection.is_empty()


def test_pop_next_removes_empty_floor():
    """
    Verify that a floor entry is removed after
    its last passenger is popped.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")

    assert collection.pop_next(5) == "P1"

    assert collection.count(5) == 0
    assert collection.floors() == []
    assert collection.is_empty()


def test_pop_next_missing_floor():
    """
    Verify that popping from a floor without passengers
    returns None and does not modify the collection.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")

    assert collection.pop_next(10) is None

    assert collection.count() == 1
    assert collection.floors() == [5]


def test_pop_next_empty_collection():
    """
    Verify that popping from an entirely empty
    collection returns None.
    """

    collection = PassengerCollection()

    assert collection.pop_next(5) is None
    assert collection.is_empty()


# --------------------------------------------------------
# pop_k()
# --------------------------------------------------------

def test_pop_k_partial():
    """
    Verify that pop_k() removes at most k passengers.

    If more than k passengers are waiting, the
    remaining passengers should stay in the queue.
    """

    collection = PassengerCollection()

    for i in range(5):
        collection.add(5, f"P{i + 1}")

    passengers = collection.pop_k(5, 3)

    assert isinstance(passengers, deque)

    assert list(passengers) == [
        "P1",
        "P2",
        "P3"
    ]

    assert collection.count(5) == 2

    assert list(collection.get(5)) == [
        "P4",
        "P5"
    ]


def test_pop_k_more_than_available():
    """
    Verify that requesting more passengers than
    are available removes only existing passengers.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")

    passengers = collection.pop_k(5, 10)

    assert list(passengers) == ["P1", "P2"]

    assert collection.is_empty()


def test_pop_k_exact_count():
    """
    Verify that removing exactly the number of
    available passengers empties the floor queue.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")

    passengers = collection.pop_k(5, 2)

    assert list(passengers) == ["P1", "P2"]
    assert collection.is_empty()


@pytest.mark.parametrize("k", [0, -1, -5])
def test_pop_k_nonpositive(k):
    """
    Verify that pop_k() returns an empty deque
    when k is zero or negative.

    The collection must remain unchanged.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")

    passengers = collection.pop_k(5, k)

    assert isinstance(passengers, deque)
    assert len(passengers) == 0

    assert collection.count(5) == 2


def test_pop_k_missing_floor():
    """
    Verify that pop_k() returns an empty deque
    when the specified floor has no passengers.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")

    passengers = collection.pop_k(10, 3)

    assert isinstance(passengers, deque)
    assert len(passengers) == 0

    assert collection.count() == 1


def test_pop_k_preserves_other_floors():
    """
    Verify that removing passengers from one floor
    does not affect passengers at other floors.
    """

    collection = PassengerCollection()

    collection.add(2, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")
    collection.add(8, "P4")

    passengers = collection.pop_k(5, 2)

    assert list(passengers) == ["P2", "P3"]

    assert collection.count(2) == 1
    assert collection.count(5) == 0
    assert collection.count(8) == 1

    assert collection.floors() == [2, 8]


# --------------------------------------------------------
# pop_all()
# --------------------------------------------------------

def test_pop_all():
    """
    Verify that pop_all() removes every passenger
    at the specified floor.

    The returned deque should preserve FIFO order.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")

    passengers = collection.pop_all(5)

    assert isinstance(passengers, deque)

    assert list(passengers) == [
        "P1",
        "P2",
        "P3"
    ]

    assert collection.is_empty()


def test_pop_all_missing_floor():
    """
    Verify that pop_all() returns an empty deque
    when no passengers exist at the requested floor.
    """

    collection = PassengerCollection()

    passengers = collection.pop_all(5)

    assert isinstance(passengers, deque)
    assert len(passengers) == 0

    assert collection.is_empty()


def test_pop_all_preserves_other_floors():
    """
    Verify that removing all passengers at one floor
    does not affect other floor queues.
    """

    collection = PassengerCollection()

    collection.add(2, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")
    collection.add(8, "P4")

    passengers = collection.pop_all(5)

    assert list(passengers) == ["P2", "P3"]

    assert collection.floors() == [2, 8]
    assert collection.count() == 2


# --------------------------------------------------------
# get()
# --------------------------------------------------------

def test_get_existing_floor():
    """
    Verify that get() returns passengers at a floor
    without removing them from the collection.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")
    collection.add(5, "P2")

    passengers = collection.get(5)

    assert list(passengers) == ["P1", "P2"]

    # Retrieval should not remove passengers.
    assert collection.count(5) == 2


def test_get_missing_floor():
    """
    Verify that get() returns an empty deque
    when the floor is not present.

    The missing floor must not be inserted into
    the internal dictionary.
    """

    collection = PassengerCollection()

    passengers = collection.get(5)

    assert isinstance(passengers, deque)
    assert len(passengers) == 0

    assert collection.is_empty()
    assert collection.floors() == []


def test_get_returns_internal_queue():
    """
    Verify the current implementation's reference semantics.

    For an existing floor, get() returns the actual
    internal deque rather than a copy.

    Modifications to the returned deque therefore affect
    the collection.

    This test documents existing behavior.
    """

    collection = PassengerCollection()

    collection.add(5, "P1")

    passengers = collection.get(5)

    passengers.append("P2")

    assert collection.count(5) == 2
    assert list(collection.get(5)) == ["P1", "P2"]


# --------------------------------------------------------
# Floor queries
# --------------------------------------------------------

def test_floors_sorted():
    """
    Verify that floors() returns occupied floors
    in ascending order, regardless of insertion order.
    """

    collection = PassengerCollection()

    collection.add(10, "P1")
    collection.add(2, "P2")
    collection.add(7, "P3")
    collection.add(1, "P4")

    assert collection.floors() == [1, 2, 7, 10]


def test_min_floor():
    """
    Verify that min_floor() returns the lowest
    floor containing passengers.
    """

    collection = PassengerCollection()

    collection.add(10, "P1")
    collection.add(3, "P2")
    collection.add(7, "P3")

    assert collection.min_floor() == 3


def test_max_floor():
    """
    Verify that max_floor() returns the highest
    floor containing passengers.
    """

    collection = PassengerCollection()

    collection.add(10, "P1")
    collection.add(3, "P2")
    collection.add(7, "P3")

    assert collection.max_floor() == 10


def test_min_max_empty():
    """
    Verify that minimum and maximum floor queries
    return None when the collection is empty.
    """

    collection = PassengerCollection()

    assert collection.min_floor() is None
    assert collection.max_floor() is None


# --------------------------------------------------------
# next_floor_up()
# --------------------------------------------------------

@pytest.mark.parametrize(
    "current_floor,expected",
    [
        (0, 2),
        (2, 5),
        (3, 5),
        (5, 8),
        (8, 10),
        (10, None),
        (15, None),
    ]
)
def test_next_floor_up(current_floor, expected):
    """
    Verify that next_floor_up() returns the nearest
    occupied floor strictly above the current floor.

    The current floor itself must not be returned.
    """

    collection = PassengerCollection()

    for floor in [2, 5, 8, 10]:
        collection.add(floor, f"P{floor}")

    assert collection.next_floor_up(current_floor) == expected


def test_next_floor_up_empty():
    """
    Verify that searching upward in an empty
    collection returns None.
    """

    collection = PassengerCollection()

    assert collection.next_floor_up(5) is None


# --------------------------------------------------------
# next_floor_down()
# --------------------------------------------------------

@pytest.mark.parametrize(
    "current_floor,expected",
    [
        (0, None),
        (2, None),
        (3, 2),
        (5, 2),
        (7, 5),
        (10, 8),
        (15, 10),
    ]
)
def test_next_floor_down(current_floor, expected):
    """
    Verify that next_floor_down() returns the nearest
    occupied floor strictly below the current floor.

    The current floor itself must not be returned.
    """

    collection = PassengerCollection()

    for floor in [2, 5, 8, 10]:
        collection.add(floor, f"P{floor}")

    assert collection.next_floor_down(current_floor) == expected


def test_next_floor_down_empty():
    """
    Verify that searching downward in an empty
    collection returns None.
    """

    collection = PassengerCollection()

    assert collection.next_floor_down(5) is None


# --------------------------------------------------------
# Passenger counting
# --------------------------------------------------------

def test_count_all_passengers():
    """
    Verify that count() without a floor argument
    returns the total number of passengers.
    """

    collection = PassengerCollection()

    collection.add(2, "P1")
    collection.add(2, "P2")
    collection.add(5, "P3")
    collection.add(8, "P4")

    assert collection.count() == 4


def test_count_specific_floor():
    """
    Verify that count(floor) returns the number
    of passengers at that floor only.
    """

    collection = PassengerCollection()

    collection.add(2, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")

    assert collection.count(2) == 1
    assert collection.count(5) == 2
    assert collection.count(8) == 0


def test_count_after_removal():
    """
    Verify that passenger counts remain accurate
    after removing passengers.
    """

    collection = PassengerCollection()

    for i in range(5):
        collection.add(5, f"P{i}")

    collection.pop_k(5, 2)

    assert collection.count(5) == 3
    assert collection.count() == 3

    collection.pop_all(5)

    assert collection.count() == 0


# --------------------------------------------------------
# Collection status
# --------------------------------------------------------

def test_is_empty():
    """
    Verify that is_empty() correctly reflects whether
    passengers are present.
    """

    collection = PassengerCollection()

    assert collection.is_empty()

    collection.add(5, "P1")

    assert not collection.is_empty()

    collection.pop_next(5)

    assert collection.is_empty()


# --------------------------------------------------------
# Python special methods
# --------------------------------------------------------

def test_len():
    """
    Verify that len(collection) returns the total
    number of passengers across all floors.
    """

    collection = PassengerCollection()

    assert len(collection) == 0

    collection.add(2, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")

    assert len(collection) == 3

    collection.pop_next(5)

    assert len(collection) == 2


def test_bool():
    """
    Verify that a collection evaluates to:
      - False when empty.
      - True when passengers are present.
    """

    collection = PassengerCollection()

    assert not collection

    collection.add(5, "P1")

    assert collection

    collection.pop_all(5)

    assert not collection


# --------------------------------------------------------
# Combined operations
# --------------------------------------------------------

def test_mixed_operations():
    """
    Verify that multiple collection operations work
    correctly together.

    This test exercises:
      - Adding passengers.
      - FIFO removal.
      - Partial removal.
      - Complete floor removal.
      - Floor queries.
      - Passenger counts.
      - Empty collection detection.
    """

    collection = PassengerCollection()

    # Add passengers to several floors.
    collection.add(2, "P1")
    collection.add(5, "P2")
    collection.add(5, "P3")
    collection.add(5, "P4")
    collection.add(8, "P5")

    assert collection.count() == 5
    assert collection.floors() == [2, 5, 8]

    # Remove the first passenger at floor 5.
    assert collection.pop_next(5) == "P2"

    assert collection.count(5) == 2

    # Remove the remaining passengers at floor 5.
    passengers = collection.pop_k(5, 2)

    assert list(passengers) == ["P3", "P4"]

    assert collection.floors() == [2, 8]

    # Verify floor navigation.
    assert collection.next_floor_up(2) == 8
    assert collection.next_floor_down(8) == 2

    # Remove all passengers at floor 2.
    assert list(collection.pop_all(2)) == ["P1"]

    assert collection.min_floor() == 8
    assert collection.max_floor() == 8

    # Remove the final passenger.
    assert collection.pop_next(8) == "P5"

    assert collection.is_empty()
    assert collection.count() == 0
    assert len(collection) == 0
    assert not collection
