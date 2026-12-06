from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.least_recently_assigned_scheduler import (
    LeastRecentlyAssignedScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    The scheduler only needs elevator IDs and does not
    inspect position, direction, capacity, or queues.
    """
    return [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System with three elevators.

    By default, all elevators are eligible.
    Individual tests may override eligibility.
    """
    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct and attach a new scheduler.

    Construction does not require System.

    set_system() initializes assignment history
    for all elevators in the attached System.
    """
    scheduler = LeastRecentlyAssignedScheduler()
    scheduler.set_system(mock_system)
    return scheduler


@pytest.fixture
def passenger():
    """
    Create a mocked incoming passenger request.

    The scheduler forwards the passenger to System
    for eligibility checking.
    """
    return Mock(id="NEW")


# ========================================================
# Helper functions
# ========================================================

def create_scheduler(system):
    """
    Construct and attach a scheduler to System.

    Returns:
        Initialized LeastRecentlyAssignedScheduler.
    """
    scheduler = LeastRecentlyAssignedScheduler()
    scheduler.set_system(system)
    return scheduler


def create_system(num_elevators):
    """
    Create a mocked System containing the requested
    number of elevators.

    All elevators are eligible by default.
    """
    system = Mock()

    system.elevators = [
        Mock(id=i)
        for i in range(num_elevators)
    ]

    system.eligible_elevators.return_value = (
        system.elevators
    )

    return system


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify the scheduler:
      - Inherits from BaseScheduler.
      - Retains the attached System reference.
      - Initializes assignment_count to zero.
      - Initializes each elevator history to -1.
    """
    assert isinstance(
        scheduler,
        LeastRecentlyAssignedScheduler
    )

    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system
    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_constructor_without_system():
    """
    Verify that the scheduler can be constructed
    independently of System.

    Assignment history is initially empty because
    no elevator collection has been attached.
    """
    scheduler = LeastRecentlyAssignedScheduler()

    assert scheduler.system is None
    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}


def test_initialization_single_elevator():
    """
    Verify attachment to a System with one elevator.
    """
    system = create_system(1)
    scheduler = create_scheduler(system)

    assert scheduler.system is system
    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {0: -1}


def test_initialization_empty_elevators():
    """
    Verify that the scheduler can attach to a mocked
    System with an empty elevator collection.

    The real System constructor normally rejects this.
    """
    system = create_system(0)
    scheduler = create_scheduler(system)

    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())


# ========================================================
# Deferred System attachment
# ========================================================

def test_set_system_initializes_history(mock_system):
    """
    Verify that set_system() initializes assignment
    history using the attached System's elevators.
    """
    scheduler = LeastRecentlyAssignedScheduler()

    assert scheduler.last_assigned == {}

    scheduler.set_system(mock_system)

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_set_system_rejects_none():
    """
    Verify that None is not a valid System reference.

    Failed attachment must preserve the unattached state.
    """
    scheduler = LeastRecentlyAssignedScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None
    assert scheduler.assignment_count == 0
    assert scheduler.last_assigned == {}


def test_set_system_rejects_different_system(mock_system):
    """
    Verify that a scheduler already attached to one
    System cannot be attached to another System.
    """
    scheduler = create_scheduler(mock_system)

    other_system = create_system(2)

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(other_system)

    assert scheduler.system is mock_system
    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }


def test_set_system_same_system_is_idempotent(
    scheduler,
    mock_system,
    passenger
):
    """
    Reattaching the same System must not clear
    assignment history.

    This is important because the scheduler is stateful.
    """
    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

    original_count = scheduler.assignment_count
    original_history = scheduler.last_assigned.copy()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system
    assert scheduler.assignment_count == original_count
    assert scheduler.last_assigned == original_history


def test_selection_after_deferred_attachment(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that a scheduler becomes operational
    after set_system() initializes its history.
    """
    scheduler = LeastRecentlyAssignedScheduler()

    scheduler.set_system(mock_system)

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.assignment_count == 1
    assert scheduler.last_assigned[0] == 0


# ========================================================
# Basic elevator selection
# ========================================================

def test_select_first_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    The first request selects elevator zero when
    all elevators are eligible and never assigned.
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
    The second request selects an elevator that
    has never received an assignment.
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
    Every elevator receives one assignment before
    any elevator receives its second assignment.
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
    With identical eligibility, least-recently-assigned
    scheduling produces a round-robin sequence.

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
    Verify assignment ordering for different elevator
    counts and numbers of requests.

    With identical eligibility, request i selects
    elevator i % num_elevators.
    """
    system = create_system(num_elevators)
    scheduler = create_scheduler(system)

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
    The only eligible elevator must be selected,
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

    Elevator 1: last assigned at sequence 5.
    Elevator 2: last assigned at sequence 3.

    Expected: Elevator 2.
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
    Never-assigned elevators have history -1 and
    must be preferred over previously assigned elevators.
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
    Ineligible elevators retain their assignment history.

    When they become eligible again, their older history
    gives them priority.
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
    Verify that eligibility is evaluated independently
    for every incoming passenger request.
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
# Tie-breaking
# ========================================================

def test_tie_selects_first_eligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Equal assignment histories are resolved using
    the order returned by System.eligible_elevators().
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
    Verify deterministic tie-breaking when two elevators
    have identical assignment sequence numbers.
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
    Unsupported journeys raise ValueError without
    changing assignment history.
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
    A failed assignment must not modify previously
    recorded assignment history.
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
    Selection fails when the attached mocked System
    contains no elevators.
    """
    system = create_system(0)
    scheduler = create_scheduler(system)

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
    A single eligible elevator receives every assignment.

    Its last_assigned sequence increases with each request.
    """
    system = create_system(1)
    scheduler = create_scheduler(system)

    elevator = system.elevators[0]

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
    Passenger identity does not change assignment order
    when eligibility remains identical.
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
    The scheduler does not directly inspect passenger
    attributes. Eligibility is delegated to System.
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
    Verify that passenger validation is delegated to System.

    The scheduler forwards None without inspecting it.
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
    Passenger registration remains System's responsibility.

    Selecting an elevator must not enqueue the passenger.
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
    Selection must not invoke methods on elevator objects.

    Only elevator IDs are accessed.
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
    Separate scheduler instances maintain independent
    assignment histories, even when attached to
    the same System.
    """
    scheduler1 = create_scheduler(mock_system)
    scheduler2 = create_scheduler(mock_system)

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
    Verify correct assignment history over many requests.

    With identical eligibility, selection cycles through
    elevators in ascending order.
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


def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler returns the original
    Elevator object, not its ID or a copy.
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler retains the original
    System object.
    """
    assert scheduler.system is mock_system


def test_eligibility_checked_for_every_request(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that System.eligible_elevators() is called
    separately for every passenger request.
    """
    num_requests = 5

    for _ in range(num_requests):
        scheduler.select_elevator(passenger)

    assert (
        mock_system.eligible_elevators.call_count
        == num_requests
    )


def test_assignment_history_not_modified_for_ineligible(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Ineligible elevators must retain their history.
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
# Reset behavior
# ========================================================

def test_reset_initial_scheduler(scheduler, mock_system):
    """
    Resetting a newly attached scheduler preserves
    its initial assignment state and System reference.
    """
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
    Reset clears assignment history after multiple
    successful assignments.

    The first request after reset should select elevator 0.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.select_elevator(passenger) is elevators[1]

    assert scheduler.assignment_count == 2

    scheduler.reset()

    assert scheduler.assignment_count == 0

    assert scheduler.last_assigned == {
        0: -1,
        1: -1,
        2: -1,
    }

    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.assignment_count == 1


def test_reset_after_changing_eligibility(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Reset clears history accumulated under different
    elevator eligibility configurations.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]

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
    Repeated resets must produce the same state
    as a single reset.
    """
    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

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
    Reset must preserve the original System reference
    and elevator collection.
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
    Scheduler.reset() must not modify individual elevators.

    Elevator state is managed separately by System.reset().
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

    Given identical eligibility, the same assignment
    sequence must be reproduced.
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
    Reset restores the initial state after an
    unsuccessful assignment attempt.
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
    Reset rebuilds assignment history using the
    current System elevator collection.

    Newly added elevators should receive history -1.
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
    Reset constructs a new assignment-history dictionary
    rather than modifying the old dictionary in place.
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
