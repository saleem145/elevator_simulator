from unittest.mock import Mock

import pytest

from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.base_scheduler import BaseScheduler


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    Each elevator has a unique ID so that the selected
    elevator can be identified during testing.

    Real Elevator objects are unnecessary because
    round-robin scheduling does not inspect elevator state.
    """

    elevators = [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2)
    ]

    return elevators


@pytest.fixture
def scheduler(elevators):
    """
    Create a fresh RoundRobinScheduler for each test.

    The scheduler starts with next_elevator = 0,
    meaning the first request should select elevator 0.
    """

    return RoundRobinScheduler(elevators)


@pytest.fixture
def passenger():
    """
    Create a mocked passenger request.

    Round-robin scheduling ignores passenger attributes,
    so a Mock is sufficient.
    """

    return Mock()


# --------------------------------------------------------
# Scheduler initialization
# --------------------------------------------------------

def test_initialization(scheduler, elevators):
    """
    Verify that the scheduler:
      - Stores the elevator collection.
      - Starts with the first elevator.
      - Inherits from BaseScheduler.
    """

    assert scheduler.elevators is elevators

    assert scheduler.next_elevator == 0

    assert isinstance(scheduler, BaseScheduler)


def test_initialization_single_elevator():
    """
    Verify that a scheduler can be initialized
    with only one elevator.
    """

    elevator = Mock(id=0)

    scheduler = RoundRobinScheduler([elevator])

    assert len(scheduler.elevators) == 1
    assert scheduler.next_elevator == 0


def test_initialization_empty_elevators():
    """
    Document the current behavior when the scheduler
    receives an empty elevator collection.

    The constructor does not reject an empty list.
    However, attempting to select an elevator raises
    IndexError because no elevator exists.

    System normally prevents this situation by requiring
    num_elevators > 0.
    """

    scheduler = RoundRobinScheduler([])

    assert scheduler.next_elevator == 0

    with pytest.raises(IndexError):
        scheduler.select_elevator(Mock())


# --------------------------------------------------------
# Elevator selection
# --------------------------------------------------------

def test_select_first_elevator(scheduler, elevators, passenger):
    """
    Verify that the first passenger request
    selects elevator 0.

    After selection, the scheduler should advance
    its index to elevator 1.
    """

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    assert scheduler.next_elevator == 1


def test_select_second_elevator(scheduler, elevators, passenger):
    """
    Verify that consecutive requests select
    successive elevators.
    """

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)

    assert first is elevators[0]
    assert second is elevators[1]

    assert scheduler.next_elevator == 2


def test_select_all_elevators(scheduler, elevators, passenger):
    """
    Verify that the scheduler selects every elevator
    exactly once during a complete scheduling cycle.
    """

    selected = [
        scheduler.select_elevator(passenger)
        for _ in range(3)
    ]

    assert selected == elevators

    # After one complete cycle, the index wraps to zero.
    assert scheduler.next_elevator == 0


# --------------------------------------------------------
# Round-robin wraparound
# --------------------------------------------------------

def test_round_robin_wraparound(scheduler, elevators, passenger):
    """
    Verify that the scheduler wraps back to the
    first elevator after selecting the last elevator.

    With three elevators, the expected sequence is:

        0 -> 1 -> 2 -> 0 -> 1 -> 2
    """

    selected = [
        scheduler.select_elevator(passenger)
        for _ in range(6)
    ]

    expected = [
        elevators[0],
        elevators[1],
        elevators[2],
        elevators[0],
        elevators[1],
        elevators[2]
    ]

    assert selected == expected

    assert scheduler.next_elevator == 0


@pytest.mark.parametrize(
    "num_elevators,num_requests",
    [
        (1, 5),
        (2, 8),
        (3, 10),
        (4, 12),
        (5, 17),
    ]
)
def test_round_robin_sequence(num_elevators, num_requests):
    """
    Verify round-robin scheduling for different
    numbers of elevators and passenger requests.

    The expected elevator index for request i is:

        i % num_elevators

    This test verifies both sequential assignment
    and correct wraparound behavior.
    """

    elevators = [
        Mock(id=i)
        for i in range(num_elevators)
    ]

    scheduler = RoundRobinScheduler(elevators)

    passenger = Mock()

    selected_ids = [
        scheduler.select_elevator(passenger).id
        for _ in range(num_requests)
    ]

    expected_ids = [
        i % num_elevators
        for i in range(num_requests)
    ]

    assert selected_ids == expected_ids

    # Verify the index points to the next elevator.
    assert scheduler.next_elevator == (
        num_requests % num_elevators
    )


# --------------------------------------------------------
# Single-elevator behavior
# --------------------------------------------------------

def test_single_elevator_repeated_selection():
    """
    Verify that a scheduler containing one elevator
    always selects that same elevator.

    The index should remain zero after every selection.
    """

    elevator = Mock(id=0)

    scheduler = RoundRobinScheduler([elevator])

    for _ in range(10):

        selected = scheduler.select_elevator(Mock())

        assert selected is elevator
        assert scheduler.next_elevator == 0


# --------------------------------------------------------
# Passenger independence
# --------------------------------------------------------

def test_different_passengers_same_sequence(scheduler, elevators):
    """
    Verify that passenger identity does not affect
    round-robin scheduling.

    The scheduler should select elevators according
    to request order, regardless of which passenger
    makes the request.
    """

    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3"),
        Mock(id="P4"),
    ]

    selected = [
        scheduler.select_elevator(passenger)
        for passenger in passengers
    ]

    assert selected == [
        elevators[0],
        elevators[1],
        elevators[2],
        elevators[0]
    ]


def test_passenger_attributes_not_accessed(scheduler, passenger):
    """
    Verify that the scheduler does not inspect
    passenger attributes.

    Round-robin scheduling depends only on the
    current elevator index and elevator collection.
    """

    scheduler.select_elevator(passenger)

    # No passenger attributes or methods should be accessed.
    assert passenger.mock_calls == []


def test_none_passenger(scheduler, elevators):
    """
    Verify that the scheduler does not require
    passenger attributes to select an elevator.

    Since the passenger argument is unused, None
    is accepted by the current implementation.

    System is responsible for validating actual requests.
    """

    selected = scheduler.select_elevator(None)

    assert selected is elevators[0]


# --------------------------------------------------------
# Scheduler responsibility
# --------------------------------------------------------

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler only selects an elevator.

    It must not call add_waiting_passenger() or otherwise
    register the passenger.

    Passenger registration is the responsibility
    of System.assign_elevator().
    """

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_scheduler_does_not_modify_elevator_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that selecting an elevator does not invoke
    any methods on the elevator objects.

    Round-robin scheduling only accesses the elevator list.
    """

    scheduler.select_elevator(passenger)

    for elevator in elevators:
        assert elevator.mock_calls == []


# --------------------------------------------------------
# Scheduler state
# --------------------------------------------------------

def test_next_elevator_index(scheduler, passenger):
    """
    Verify that next_elevator always identifies
    the elevator that will receive the next request.
    """

    assert scheduler.next_elevator == 0

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 1

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 2

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 0


def test_independent_scheduler_instances(elevators, passenger):
    """
    Verify that separate scheduler instances maintain
    independent round-robin indices.

    Assignments made by one scheduler should not
    affect the state of another scheduler.
    """

    scheduler1 = RoundRobinScheduler(elevators)
    scheduler2 = RoundRobinScheduler(elevators)

    scheduler1.select_elevator(passenger)
    scheduler1.select_elevator(passenger)

    assert scheduler1.next_elevator == 2

    # The second scheduler has not processed requests.
    assert scheduler2.next_elevator == 0

    selected = scheduler2.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler2.next_elevator == 1


def test_large_number_of_requests(elevators, passenger):
    """
    Verify that round-robin scheduling remains correct
    over a large number of assignments.

    This also checks that the index continues wrapping
    correctly over repeated cycles.
    """

    scheduler = RoundRobinScheduler(elevators)

    num_requests = 1000

    for i in range(num_requests):

        selected = scheduler.select_elevator(passenger)

        assert selected is elevators[i % len(elevators)]

    assert scheduler.next_elevator == (
        num_requests % len(elevators)
    )


# --------------------------------------------------------
# Elevator reference semantics
# --------------------------------------------------------

def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler returns the original
    elevator object rather than a copy or an index.
    """

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_scheduler_retains_elevator_list_reference(elevators):
    """
    Verify that the scheduler retains a reference
    to the original elevator collection.

    The base scheduler does not copy the elevator list.
    """

    scheduler = RoundRobinScheduler(elevators)

    assert scheduler.elevators is elevators


# --------------------------------------------------------
# Additional edge cases
# --------------------------------------------------------

def test_selection_after_multiple_cycles(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler continues operating
    correctly after several complete cycles.
    """

    # Complete five cycles of three elevators.
    for _ in range(15):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 0

    # The next request should select the first elevator.
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.next_elevator == 1
