from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler
)


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    Real Elevator objects are unnecessary because the
    scheduler does not inspect elevator movement, direction,
    capacity, or passenger queues.

    It only requires each elevator's ID.
    """

    return [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System containing three elevators.

    By default, every elevator is eligible for every
    passenger request.

    Individual tests can override eligible_elevators()
    to simulate zoned and express elevator configurations.
    """

    system = Mock()

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh LeastRecentlyAssignedScheduler.

    Initially:
      - assignment_count = 0
      - Every elevator has last_assigned = -1

    Each test receives an independent scheduler instance.
    """

    return LeastRecentlyAssignedScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a mocked passenger request.

    The scheduler does not inspect passenger attributes.
    It forwards the passenger to System to determine
    which elevators are eligible.
    """

    return Mock()


# --------------------------------------------------------
# Scheduler initialization
# --------------------------------------------------------

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Inherits from BaseScheduler.
      - Retains the original System reference.
      - Initializes the assignment counter to zero.
      - Initializes all elevator assignment histories to -1.
    """

    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_initialization_single_elevator():
    """
    Verify that a scheduler can be initialized with
    a System containing only one elevator.
    """

    elevator = Mock(id=0)

    system = Mock()
    system.elevators = [elevator]
    system.eligible_elevators.return_value = [elevator]

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.system is system
    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {0: -1}


def test_initialization_empty_elevators():
    """
    Verify that the scheduler constructor accepts
    a System with an empty elevator collection.

    The real System constructor rejects empty collections,
    but the scheduler itself does not validate them.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}


# --------------------------------------------------------
# Basic elevator selection
# --------------------------------------------------------

def test_select_first_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the first passenger is assigned to
    elevator zero when all elevators are eligible.

    Initially all elevators have last_assigned = -1.

    Ties are resolved by selecting the first eligible
    elevator in the collection.
    """

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    assert scheduler.assignment_count == 1

    assert scheduler.last_assigned == {
        0: 0,
        1: -1,
        2: -1,
    }


def test_select_second_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the second assignment selects elevator 1.

    Elevator 0 has already received an assignment,
    while elevators 1 and 2 have never been assigned.
    """

    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)

    assert first is elevators[0]
    assert second is elevators[1]

    assert scheduler.assignment_count == 2

    assert scheduler.last_assigned == {
        0: 0,
        1: 1,
        2: -1,
    }


def test_select_all_elevators(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that all elevators receive an assignment
    before any elevator receives a second assignment.

    When every elevator is eligible, the initial
    assignment sequence resembles round robin.
    """

    selected = [
        scheduler.select_elevator(passenger)
        for _ in range(3)
    ]

    assert selected == elevators

    assert scheduler.assignment_count == 3

    assert scheduler.last_assigned == {
        0: 0,
        1: 1,
        2: 2,
    }


# --------------------------------------------------------
# Repeated assignment cycles
# --------------------------------------------------------

def test_repeated_assignment_sequence(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that all elevators receive assignments
    in least-recently-assigned order.

    With identical eligibility, the expected sequence is:

        0 -> 1 -> 2 -> 0 -> 1 -> 2
    """

    selected = [
        scheduler.select_elevator(passenger)
        for _ in range(6)
    ]

    assert selected == [
        elevators[0],
        elevators[1],
        elevators[2],
        elevators[0],
        elevators[1],
        elevators[2],
    ]

    assert scheduler.assignment_count == 6

    assert scheduler.last_assigned == {
        0: 3,
        1: 4,
        2: 5,
    }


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
def test_assignment_sequence(
    num_elevators,
    num_requests
):
    """
    Verify least-recently-assigned scheduling for
    different numbers of elevators and requests.

    When every elevator is eligible, the expected
    assignment sequence is equivalent to round robin.

    The assignment counter should equal the number
    of successful selections.
    """

    elevators = [
        Mock(id=i)
        for i in range(num_elevators)
    ]

    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    scheduler = LeastRecentlyAssignedScheduler(system)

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

    assert scheduler.assignment_count == num_requests


# --------------------------------------------------------
# Eligibility-aware scheduling
# --------------------------------------------------------

def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that the scheduler selects the only eligible
    elevator even when other elevators have older
    assignment histories.

    This simulates a zoned elevator configuration.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: 0,
    }

    assert scheduler.assignment_count == 1


def test_select_oldest_among_eligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that selection considers assignment history
    only among eligible elevators.

    Elevator 0 is the oldest but is ineligible.

    Eligible elevators:
      - Elevator 1: Last assigned at sequence 5.
      - Elevator 2: Last assigned at sequence 3.

    Elevator 2 should be selected.
    """

    scheduler.last_assigned = {
        0: 0,
        1: 5,
        2: 3,
    }

    scheduler.assignment_count = 6

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    assert scheduler.last_assigned == {
        0: 0,
        1: 5,
        2: 6,
    }

    assert scheduler.assignment_count == 7


def test_prefer_never_assigned_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that an elevator never previously assigned
    receives priority over previously assigned elevators.

    A last_assigned value of -1 represents an elevator
    that has never received a passenger assignment.
    """

    scheduler.last_assigned = {
        0: 5,
        1: -1,
        2: 3,
    }

    scheduler.assignment_count = 6

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]

    assert scheduler.last_assigned[1] == 6
    assert scheduler.assignment_count == 7


def test_skipped_elevator_retains_history(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that ineligible elevators retain their
    assignment history.

    Unlike round robin, least-recently-assigned scheduling
    does not advance a global elevator index.

    An elevator that is skipped remains eligible for
    priority when it can serve a future passenger.
    """

    # Only elevators 0 and 2 are eligible.
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

    assert scheduler.last_assigned == {
        0: 0,
        1: -1,
        2: 1,
    }

    # All elevators become eligible.
    mock_system.eligible_elevators.return_value = elevators

    selected = scheduler.select_elevator(passenger)

    # Elevator 1 has never received an assignment.
    assert selected is elevators[1]

    assert scheduler.last_assigned[1] == 2


def test_changing_eligibility(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligibility is evaluated separately
    for each passenger request.

    This simulates requests between different zones.
    """

    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3"),
        Mock(id="P4"),
    ]

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]],
        [elevators[0], elevators[1]],
        elevators,
    ]

    selected = [
        scheduler.select_elevator(passenger)
        for passenger in passengers
    ]

    assert selected == [
        elevators[0],
        elevators[2],
        elevators[1],
        elevators[0],
    ]

    assert scheduler.assignment_count == 4

    assert scheduler.last_assigned == {
        0: 3,
        1: 2,
        2: 1,
    }


# --------------------------------------------------------
# Tie-breaking behavior
# --------------------------------------------------------

def test_tie_selects_first_eligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that ties are resolved using the order
    returned by System.eligible_elevators().

    Both elevators have identical assignment histories.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]

    assert scheduler.last_assigned[2] == 0


def test_tie_after_previous_assignments(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that equal assignment history values
    are resolved by eligible elevator ordering.

    Although normal successful assignments have
    unique sequence numbers, manually constructed
    ties should still behave deterministically.
    """

    scheduler.last_assigned = {
        0: 5,
        1: 5,
        2: 8,
    }

    scheduler.assignment_count = 9

    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[0],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]

    assert scheduler.last_assigned[1] == 9


# --------------------------------------------------------
# No eligible elevators
# --------------------------------------------------------

def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that an unsupported passenger journey
    raises ValueError.

    Assignment history and assignment counter must
    remain unchanged when selection fails.
    """

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_no_eligible_after_previous_assignments(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that a failed selection does not modify
    assignment history after previous successful
    assignments.
    """

    scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 1

    previous_history = scheduler.last_assigned.copy()

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(ValueError):
        scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 1
    assert scheduler.last_assigned == previous_history


def test_empty_system_selection():
    """
    Verify that an empty mocked System causes
    selection to raise ValueError.

    The actual System constructor prevents empty
    elevator collections, but this tests the
    scheduler independently.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = LeastRecentlyAssignedScheduler(system)

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}


# --------------------------------------------------------
# Single-elevator behavior
# --------------------------------------------------------

def test_single_elevator_repeated_selection():
    """
    Verify that a scheduler with one eligible elevator
    repeatedly selects that elevator.

    The assignment counter should increase with
    every successful selection.
    """

    elevator = Mock(id=0)

    system = Mock()
    system.elevators = [elevator]
    system.eligible_elevators.return_value = [elevator]

    scheduler = LeastRecentlyAssignedScheduler(system)

    for i in range(10):

        selected = scheduler.select_elevator(Mock())

        assert selected is elevator

        assert scheduler.last_assigned[0] == i

        assert scheduler.assignment_count == i + 1


# --------------------------------------------------------
# Passenger independence
# --------------------------------------------------------

def test_different_passengers_same_sequence(
    scheduler,
    elevators
):
    """
    Verify that passenger identity does not affect
    assignment ordering when eligibility is identical.

    The scheduler only uses the eligible elevator set
    and its assignment history.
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
        elevators[0],
    ]


def test_passenger_attributes_not_accessed(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the scheduler does not directly
    inspect passenger attributes.

    Eligibility determination is delegated to System.
    """

    scheduler.select_elevator(passenger)

    assert passenger.mock_calls == []

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_none_passenger(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that the scheduler forwards the passenger
    argument to System without inspecting it.

    System is responsible for validating actual requests.

    The mocked System returns all elevators as eligible.
    """

    selected = scheduler.select_elevator(None)

    assert selected is elevators[0]

    mock_system.eligible_elevators.assert_called_once_with(
        None
    )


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

    System.assign_elevator() remains responsible
    for registering passengers.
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
    Verify that selection does not invoke methods
    on the elevator objects.

    The scheduler only accesses elevator IDs.
    """

    scheduler.select_elevator(passenger)

    for elevator in elevators:
        assert elevator.mock_calls == []


# --------------------------------------------------------
# Scheduler state
# --------------------------------------------------------

def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that separate scheduler instances maintain
    independent assignment histories.

    Assignments made by one scheduler must not
    affect another scheduler's state.
    """

    scheduler1 = LeastRecentlyAssignedScheduler(mock_system)
    scheduler2 = LeastRecentlyAssignedScheduler(mock_system)

    scheduler1.select_elevator(passenger)
    scheduler1.select_elevator(passenger)

    assert scheduler1.assignment_count == 2
    assert scheduler2.assignment_count == 0

    assert scheduler1.last_assigned == {
        0: 0,
        1: 1,
        2: -1,
    }

    assert scheduler2.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    selected = scheduler2.select_elevator(passenger)

    assert selected is elevators[0]

    assert scheduler2.assignment_count == 1


def test_large_number_of_requests(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that assignment ordering remains correct
    over many requests.

    With all elevators eligible, assignments should
    cycle evenly through the collection.
    """

    num_requests = 1000

    for i in range(num_requests):

        selected = scheduler.select_elevator(passenger)

        assert selected is elevators[i % len(elevators)]

    assert scheduler.assignment_count == num_requests

    # Verify that each elevator's history reflects
    # its most recent assignment sequence.
    for elevator in elevators:

        expected = max(
            i
            for i in range(num_requests)
            if i % len(elevators) == elevator.id
        )

        assert scheduler.last_assigned[elevator.id] == expected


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
    Elevator object rather than an ID or a copy.
    """

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler retains the original
    System reference.

    This behavior is inherited from BaseScheduler.
    """

    assert scheduler.system is mock_system


# --------------------------------------------------------
# Additional edge cases
# --------------------------------------------------------

def test_eligibility_checked_for_every_request(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that System.eligible_elevators() is called
    once for every passenger assignment.

    This ensures that eligibility is not cached
    between requests.
    """

    num_requests = 5

    for _ in range(num_requests):
        scheduler.select_elevator(passenger)

    assert mock_system.eligible_elevators.call_count == num_requests


def test_assignment_history_not_modified_for_ineligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that selecting an elevator does not modify
    the assignment history of ineligible elevators.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    scheduler.select_elevator(passenger)

    assert scheduler.last_assigned == {
        0: -1,
        1: 0,
        2: -1,
    }

    assert scheduler.assignment_count == 1
