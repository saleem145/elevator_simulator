from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    Real Elevator objects are unnecessary because the
    scheduler only accesses elevator IDs.

    The scheduler does not inspect elevator position,
    direction, occupancy, or passenger queues.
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

    Tests can override eligible_elevators() to simulate
    zoned and express elevator configurations.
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

    The scheduler forwards the passenger to System
    to determine which elevators are eligible.
    """
    return Mock()


# ========================================================
# Scheduler initialization
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify inheritance, System reference, and initial
    assignment history.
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
    Verify initialization with a single elevator.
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
    an empty elevator collection.

    System normally rejects empty collections.
    """
    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = LeastRecentlyAssignedScheduler(system)

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}


# ========================================================
# Basic elevator selection
# ========================================================

def test_select_first_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the first passenger is assigned
    to Elevator 0 when all elevators are eligible.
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
    Verify that the second assignment selects
    an elevator that has never been assigned.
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
    Verify that every elevator receives an assignment
    before any elevator receives a second assignment.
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


# ========================================================
# Repeated assignment cycles
# ========================================================

def test_repeated_assignment_sequence(
    scheduler,
    elevators,
    passenger
):
    """
    Verify the assignment sequence when all elevators
    remain eligible.

    Expected:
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
    Verify assignment ordering for different
    numbers of elevators and requests.

    With identical eligibility, the sequence
    is equivalent to round robin.
    """
    elevators = [
        Mock(id=i)
        for i in range(num_elevators)
    ]

    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    scheduler = LeastRecentlyAssignedScheduler(system)

    selected_ids = [
        scheduler.select_elevator(Mock()).id
        for _ in range(num_requests)
    ]

    expected_ids = [
        i % num_elevators
        for i in range(num_requests)
    ]

    assert selected_ids == expected_ids
    assert scheduler.assignment_count == num_requests


# ========================================================
# Eligibility-aware scheduling
# ========================================================

def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that the only eligible elevator is selected,
    regardless of other elevators' assignment histories.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]
    assert scheduler.assignment_count == 1

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: 0,
    }


def test_select_oldest_among_eligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that selection minimizes last_assigned
    among eligible elevators only.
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
    elevators,
    passenger
):
    """
    Verify that never-assigned elevators have priority
    over previously assigned elevators.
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
    assignment histories.

    When they become eligible again, their older
    assignment history should give them priority.
    """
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

    mock_system.eligible_elevators.return_value = elevators

    selected = scheduler.select_elevator(passenger)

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


# ========================================================
# Tie-breaking behavior
# ========================================================

def test_tie_selects_first_eligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that equal assignment histories are resolved
    using eligible elevator order.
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
    Verify deterministic tie-breaking after
    manually constructing equal assignment histories.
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


# ========================================================
# No eligible elevators
# ========================================================

def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that unsupported journeys raise ValueError
    without changing assignment history.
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
    passenger
):
    """
    Verify that a failed assignment does not modify
    existing assignment history.
    """
    scheduler.select_elevator(passenger)

    previous_history = scheduler.last_assigned.copy()

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(ValueError):
        scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 1
    assert scheduler.last_assigned == previous_history


def test_empty_system_selection():
    """
    Verify that selection fails when the mocked System
    contains no elevators.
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


# ========================================================
# Single-elevator behavior
# ========================================================

def test_single_elevator_repeated_selection():
    """
    Verify repeated assignments when only one elevator
    exists and is eligible.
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


# ========================================================
# Passenger independence
# ========================================================

def test_different_passengers_same_sequence(
    scheduler,
    elevators
):
    """
    Verify that passenger identity does not change
    assignment order when eligibility is identical.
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
    Verify that passenger validation is delegated
    to System.
    """
    selected = scheduler.select_elevator(None)

    assert selected is elevators[0]

    mock_system.eligible_elevators.assert_called_once_with(
        None
    )


# ========================================================
# Scheduler responsibility
# ========================================================

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that passenger registration remains
    System's responsibility.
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
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        assert elevator.mock_calls == []


# ========================================================
# Scheduler state
# ========================================================

def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that separate scheduler instances maintain
    independent assignment histories.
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
    Verify assignment ordering over many requests.
    """
    num_requests = 1000

    for i in range(num_requests):
        selected = scheduler.select_elevator(passenger)

        assert selected is elevators[i % len(elevators)]

    assert scheduler.assignment_count == num_requests

    for elevator in elevators:
        expected = max(
            i
            for i in range(num_requests)
            if i % len(elevators) == elevator.id
        )

        assert scheduler.last_assigned[elevator.id] == expected


# ========================================================
# Elevator reference semantics
# ========================================================

def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler returns the original
    Elevator object rather than an ID or copy.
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
    """
    assert scheduler.system is mock_system


# ========================================================
# Additional edge cases
# ========================================================

def test_eligibility_checked_for_every_request(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that eligibility is evaluated separately
    for every passenger request.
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
    Verify that ineligible elevators do not have
    their assignment history modified.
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


# ========================================================
# Scheduler reset
# ========================================================

def test_reset_initial_scheduler(scheduler, mock_system):
    """
    Verify that resetting a newly initialized scheduler
    preserves its initial state.
    """
    assert scheduler.assignment_count == 0

    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    assert scheduler.system is mock_system


def test_reset_after_assignments(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that reset() clears assignment history
    after multiple successful assignments.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.select_elevator(passenger) is elevators[1]

    assert scheduler.assignment_count == 2

    assert scheduler.last_assigned == {
        0: 0,
        1: 1,
        2: -1,
    }

    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    assert scheduler.select_elevator(passenger) is elevators[0]

    assert scheduler.assignment_count == 1
    assert scheduler.last_assigned[0] == 0


def test_reset_after_changing_eligibility(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that reset() clears assignment history
    after assignments involving different eligibility sets.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: 0,
    }

    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    assert scheduler.select_elevator(passenger) is elevators[1]
    assert scheduler.assignment_count == 2

    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_reset_is_idempotent(scheduler, passenger):
    """
    Verify that repeated resets produce the same state
    as a single reset.
    """
    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 2

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_reset_preserves_system_reference(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that reset() preserves the original System
    reference and elevator collection.
    """
    original_system = scheduler.system
    original_elevators = scheduler.system.elevators

    scheduler.select_elevator(passenger)

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system is mock_system
    assert scheduler.system.elevators is original_elevators


def test_reset_does_not_modify_elevators(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that scheduler.reset() does not modify
    individual elevators.
    """
    scheduler.select_elevator(passenger)

    scheduler.reset()

    for elevator in elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


def test_reset_reproduces_assignment_sequence(
    scheduler,
    elevators,
    passenger
):
    """
    Verify deterministic replay after reset.
    """
    first_run = [
        scheduler.select_elevator(passenger)
        for _ in range(10)
    ]

    scheduler.reset()

    second_run = [
        scheduler.select_elevator(passenger)
        for _ in range(10)
    ]

    expected = [
        elevators[i % len(elevators)]
        for i in range(10)
    ]

    assert first_run == expected
    assert second_run == expected
    assert scheduler.assignment_count == 10


def test_reset_after_failed_assignment(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that reset() restores the initial state
    after an unsuccessful assignment.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.assignment_count == 1

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 1

    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_reset_rebuilds_assignment_history(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that reset() rebuilds assignment history
    using the current System elevator collection.
    """
    new_elevator = Mock(id=3)

    mock_system.elevators.append(new_elevator)

    assert 3 not in scheduler.last_assigned

    scheduler.reset()

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
        3: -1,
    }

    assert scheduler.assignment_count == 0


def test_reset_creates_new_history_dictionary(
    scheduler,
    passenger
):
    """
    Verify that reset() constructs a new assignment
    history dictionary instead of modifying the old one.
    """
    scheduler.select_elevator(passenger)

    old_history = scheduler.last_assigned

    assert old_history[0] == 0

    scheduler.reset()

    assert scheduler.last_assigned is not old_history

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    assert old_history[0] == 0
