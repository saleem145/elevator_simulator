
from unittest.mock import Mock

import pytest

from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.base_scheduler import BaseScheduler


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    Real Elevator objects are unnecessary because
    RoundRobinScheduler does not inspect elevator
    position, direction, capacity, or passenger queues.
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

    By default, all elevators are eligible.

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
    Create a fresh RoundRobinScheduler for each test.

    The scheduler starts at index zero and receives
    the System instance rather than an elevator list.
    """
    return RoundRobinScheduler(mock_system)


@pytest.fixture
def passenger():
    """
    Create a mocked passenger request.

    The scheduler delegates eligibility checking
    to System and does not inspect passenger attributes.
    """
    return Mock()


# ========================================================
# Scheduler initialization
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Stores the System reference.
      - Starts at elevator index zero.
      - Inherits from BaseScheduler.
    """
    assert scheduler.system is mock_system
    assert scheduler.next_elevator == 0
    assert isinstance(scheduler, BaseScheduler)


def test_initialization_single_elevator():
    """
    Verify that the scheduler can be initialized
    with a System containing one elevator.
    """
    elevator = Mock(id=0)

    system = Mock()
    system.elevators = [elevator]
    system.eligible_elevators.return_value = [elevator]

    scheduler = RoundRobinScheduler(system)

    assert scheduler.system is system
    assert scheduler.next_elevator == 0


def test_initialization_empty_elevators():
    """
    Verify that the scheduler constructor does not
    independently validate elevator counts.

    System normally rejects an empty elevator collection.

    If no eligible elevators are available, selection
    must raise ValueError.
    """
    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = RoundRobinScheduler(system)

    assert scheduler.next_elevator == 0

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())


# ========================================================
# Basic elevator selection
# ========================================================

def test_select_first_elevator(scheduler, elevators, passenger):
    """
    Verify that the first request selects elevator zero
    when all elevators are eligible.
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.next_elevator == 1


def test_select_second_elevator(scheduler, elevators, passenger):
    """
    Verify that consecutive requests select successive
    eligible elevators.
    """
    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)

    assert first is elevators[0]
    assert second is elevators[1]
    assert scheduler.next_elevator == 2


def test_select_all_elevators(scheduler, elevators, passenger):
    """
    Verify that every elevator is selected exactly once
    during a complete cycle when all are eligible.
    """
    selected = [
        scheduler.select_elevator(passenger)
        for _ in range(3)
    ]

    assert selected == elevators
    assert scheduler.next_elevator == 0


# ========================================================
# Round-robin wraparound
# ========================================================

def test_round_robin_wraparound(scheduler, elevators, passenger):
    """
    Verify that the scheduler wraps back to elevator zero
    after selecting the final elevator.

    Expected sequence:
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
    Verify sequential selection and wraparound for
    different elevator counts.

    When all elevators are eligible, request i should
    select elevator i % num_elevators.
    """
    elevators = [
        Mock(id=i)
        for i in range(num_elevators)
    ]

    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    scheduler = RoundRobinScheduler(system)

    selected_ids = [
        scheduler.select_elevator(Mock()).id
        for _ in range(num_requests)
    ]

    assert selected_ids == [
        i % num_elevators
        for i in range(num_requests)
    ]

    assert scheduler.next_elevator == (
        num_requests % num_elevators
    )


# ========================================================
# Eligibility-aware scheduling
# ========================================================

def test_skip_first_ineligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that an ineligible elevator at the current
    round-robin index is skipped.

    Elevator 0 is ineligible.
    Elevators 1 and 2 are eligible.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]
    assert scheduler.next_elevator == 2


def test_skip_multiple_ineligible_elevators(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that the scheduler can skip multiple
    consecutive ineligible elevators.

    Only elevator 2 is eligible.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]
    assert scheduler.next_elevator == 0


def test_wraparound_when_searching_for_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that eligibility searching wraps around
    the elevator collection.

    Start at index 2, but only elevator 0 is eligible.
    """
    scheduler.next_elevator = 2

    mock_system.eligible_elevators.return_value = [
        elevators[0]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.next_elevator == 1


def test_only_one_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that repeated requests select the same
    elevator when it is the only eligible elevator.

    The round-robin index must still advance to the
    position following the selected elevator.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    for _ in range(5):
        selected = scheduler.select_elevator(passenger)

        assert selected is elevators[1]
        assert scheduler.next_elevator == 2


def test_changing_eligibility(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that eligibility is evaluated separately
    for each passenger request.

    This simulates passengers travelling between
    different zones of the building.
    """
    # Request 1: All elevators are eligible.
    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.next_elevator == 1

    # Request 2: Only elevator 2 is eligible.
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]
    assert scheduler.next_elevator == 0

    # Request 3: Elevators 0 and 1 are eligible.
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[1]
    ]

    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.next_elevator == 1

    # Request 4: All elevators are eligible again.
    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[1]
    assert scheduler.next_elevator == 2


def test_eligible_list_order_does_not_change_rotation(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that selection follows System.elevators order,
    not the ordering of eligible_elevators().

    This preserves a consistent global rotation.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.next_elevator == 1


def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that an unsupported journey raises ValueError.

    The scheduler index must remain unchanged because
    no assignment was made.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 0


def test_no_eligible_elevators_after_previous_assignment(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that a failed assignment does not reset
    the round-robin position.
    """
    scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 1

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(ValueError):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 1


# ========================================================
# Defensive validation
# ========================================================

def test_eligible_elevator_not_in_system(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the scheduler raises RuntimeError if
    System returns an eligible elevator that is not
    present in its elevator collection.

    This is a defensive check against inconsistent
    System state.
    """
    unknown_elevator = Mock(id=99)

    mock_system.eligible_elevators.return_value = [
        unknown_elevator
    ]

    with pytest.raises(
        RuntimeError,
        match="Eligible elevator not found"
    ):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 0


def test_eligibility_uses_object_identity(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that eligibility matching uses object identity
    rather than equality.

    Two different elevator objects may compare equal
    if Elevator later implements custom __eq__().
    """
    equal_elevator = Mock(id=99)
    equal_elevator.__eq__ = Mock(return_value=True)

    mock_system.eligible_elevators.return_value = [
        equal_elevator,
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]
    assert scheduler.next_elevator == 2


# ========================================================
# Single-elevator behavior
# ========================================================

def test_single_elevator_repeated_selection():
    """
    Verify that a one-elevator System always selects
    that elevator when it is eligible.
    """
    elevator = Mock(id=0)

    system = Mock()
    system.elevators = [elevator]
    system.eligible_elevators.return_value = [elevator]

    scheduler = RoundRobinScheduler(system)

    for _ in range(10):
        assert scheduler.select_elevator(Mock()) is elevator
        assert scheduler.next_elevator == 0


# ========================================================
# Passenger independence
# ========================================================

def test_different_passengers_same_sequence(
    scheduler,
    elevators
):
    """
    Verify that passenger identity does not change
    the round-robin sequence when eligibility is identical.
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


def test_passenger_attributes_not_accessed(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that RoundRobinScheduler does not directly
    inspect passenger attributes.

    Passenger eligibility is delegated to System.
    """
    scheduler.select_elevator(passenger)

    assert passenger.mock_calls == []

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_none_passenger(scheduler, mock_system, elevators):
    """
    Verify that the scheduler forwards the passenger
    argument to System without inspecting it.

    System is responsible for passenger validation.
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
    Verify that the scheduler only selects an elevator.

    Passenger registration is handled by System.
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
    methods on the elevator objects.

    The scheduler only checks identity against the
    eligible collection returned by System.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        assert elevator.mock_calls == []


# ========================================================
# Scheduler state
# ========================================================

def test_next_elevator_index(scheduler, passenger):
    """
    Verify that next_elevator identifies the starting
    index for the next assignment.
    """
    assert scheduler.next_elevator == 0

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 1

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 2

    scheduler.select_elevator(passenger)
    assert scheduler.next_elevator == 0


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that separate scheduler instances maintain
    independent round-robin indices.
    """
    scheduler1 = RoundRobinScheduler(mock_system)
    scheduler2 = RoundRobinScheduler(mock_system)

    scheduler1.select_elevator(passenger)
    scheduler1.select_elevator(passenger)

    assert scheduler1.next_elevator == 2
    assert scheduler2.next_elevator == 0

    selected = scheduler2.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler2.next_elevator == 1


def test_large_number_of_requests(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler remains correct over
    many repeated assignment cycles.
    """
    num_requests = 1000

    for i in range(num_requests):
        selected = scheduler.select_elevator(passenger)

        assert selected is elevators[i % len(elevators)]

    assert scheduler.next_elevator == (
        num_requests % len(elevators)
    )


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
    Elevator object rather than a copy or index.
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler retains the original
    System reference rather than an elevator-list copy.
    """
    assert scheduler.system is mock_system


# ========================================================
# Additional edge cases
# ========================================================

def test_selection_after_multiple_cycles(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the scheduler continues operating
    correctly after several complete cycles.
    """
    for _ in range(15):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 0

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]
    assert scheduler.next_elevator == 1


# ========================================================
# Scheduler reset
# ========================================================

def test_reset_initial_scheduler(scheduler, mock_system):
    """
    Verify that resetting a newly initialized scheduler
    leaves its round-robin index at zero.

    The System reference must remain unchanged.
    """
    assert scheduler.next_elevator == 0

    scheduler.reset()

    assert scheduler.next_elevator == 0
    assert scheduler.system is mock_system


def test_reset_after_assignments(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that reset() restores the initial index
    after multiple passenger assignments.

    The first assignment following reset should select
    Elevator 0 when all elevators are eligible.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.select_elevator(passenger) is elevators[1]

    assert scheduler.next_elevator == 2

    scheduler.reset()

    assert scheduler.next_elevator == 0

    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.next_elevator == 1


def test_reset_after_eligibility_skipping(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that reset() restores the round-robin index
    after assignments that skip ineligible elevators.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]
    assert scheduler.next_elevator == 0

    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    assert scheduler.select_elevator(passenger) is elevators[1]
    assert scheduler.next_elevator == 2

    scheduler.reset()

    assert scheduler.next_elevator == 0

    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.next_elevator == 1


def test_reset_is_idempotent(scheduler, passenger):
    """
    Verify that calling reset() repeatedly produces
    the same scheduler state as calling it once.
    """
    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 2

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.next_elevator == 0


def test_reset_preserves_system_reference(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that reset() changes only the scheduling index.

    The original System reference and elevator collection
    must be preserved.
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
    Verify that resetting the scheduler does not reset
    or modify individual elevators.

    Elevator state is managed by System.reset().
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
    Verify deterministic replay.

    Given identical eligibility, the scheduler must
    produce the same assignment sequence after reset.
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


def test_reset_after_failed_assignment(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that reset() restores the initial index
    after an unsuccessful assignment attempt.
    """
    assert scheduler.select_elevator(passenger) is elevators[0]
    assert scheduler.next_elevator == 1

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)

    assert scheduler.next_elevator == 1

    scheduler.reset()

    assert scheduler.next_elevator == 0

    mock_system.eligible_elevators.return_value = elevators

    assert scheduler.select_elevator(passenger) is elevators[0]
