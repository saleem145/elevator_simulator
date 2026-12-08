import random
from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.random_scheduler import RandomScheduler


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    RandomScheduler does not inspect elevator state,
    so real Elevator instances are unnecessary.
    """
    return [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System.

    All elevators are eligible by default.
    """
    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    system.current_time = 0

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct a seeded RandomScheduler and
    attach it to System.
    """
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.
    """
    return Mock(
        id="NEW",
        source=2,
        destination=10,
        direction=1
    )


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify scheduler inheritance and System attachment.
    """
    assert isinstance(scheduler, RandomScheduler)
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system
    assert scheduler.seed == 42


def test_constructor_starts_without_system():
    """
    Scheduler construction must not require System.
    """
    scheduler = RandomScheduler()

    assert scheduler.system is None
    assert scheduler.seed is 0


def test_constructor_with_seed():
    """
    Verify that a supplied seed is stored.
    """
    scheduler = RandomScheduler(seed=123)

    assert scheduler.seed == 123
    assert isinstance(scheduler.rng, random.Random)


def test_constructor_without_seed():
    """
    Verify that the default constructor creates
    an independent random number generator.
    """
    scheduler = RandomScheduler()

    assert scheduler.seed is 0
    assert isinstance(scheduler.rng, random.Random)


def test_inherits_select_elevator(scheduler):
    """
    Verify that minimum-cost elevator selection
    is inherited from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_own_cost(scheduler):
    """
    Verify that RandomScheduler implements cost().
    """
    assert (
        scheduler.cost.__func__
        is RandomScheduler.cost
    )

    assert (
        scheduler.cost.__func__
        is not CostBasedScheduler.cost
    )


def test_implements_own_reset(scheduler):
    """
    RandomScheduler overrides reset() to
    reinitialize its random number generator.
    """
    assert (
        scheduler.reset.__func__
        is RandomScheduler.reset
    )


# ========================================================
# System attachment
# ========================================================

def test_set_system_attaches_reference(mock_system):
    """
    Verify that set_system() stores the exact
    System reference.
    """
    scheduler = RandomScheduler(seed=42)

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    None cannot be attached as System.
    """
    scheduler = RandomScheduler(seed=42)

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    An attached scheduler cannot be attached
    to another System instance.
    """
    scheduler = RandomScheduler(seed=42)

    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system):
    """
    Reattaching the same System must preserve
    the scheduler's random generator state.
    """
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)

    original_rng = scheduler.rng
    original_state = scheduler.rng.getstate()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system
    assert scheduler.rng is original_rng
    assert scheduler.rng.getstate() == original_state


# ========================================================
# Random cost generation
# ========================================================

def test_cost_returns_float(scheduler, elevators, passenger):
    """
    cost() must return a Python float.
    """
    result = scheduler.cost(elevators[0], passenger)

    assert type(result) is float


def test_cost_between_zero_and_one(
    scheduler, elevators, passenger
):
    """
    Random costs must lie in the interval [0, 1).
    """
    costs = [
        scheduler.cost(elevators[0], passenger)
        for _ in range(1000)
    ]

    assert all(
        0.0 <= cost < 1.0
        for cost in costs
    )


def test_cost_generates_different_values(
    scheduler, elevators, passenger
):
    """
    Consecutive calls should generate different
    values for a fixed seed.

    Verify against the deterministic sequence.
    """
    expected_rng = random.Random(42)

    expected = [
        expected_rng.random()
        for _ in range(10)
    ]

    actual = [
        scheduler.cost(elevators[0], passenger)
        for _ in range(10)
    ]

    assert actual == expected
    assert len(set(actual)) == 10


def test_cost_matches_python_random_sequence(
    scheduler, elevators, passenger
):
    """
    Verify that the scheduler uses random.Random(seed)
    rather than Python's global random generator.
    """
    expected_rng = random.Random(42)

    for _ in range(20):
        expected = expected_rng.random()
        actual = scheduler.cost(elevators[0], passenger)

        assert actual == expected


def test_cost_does_not_inspect_elevator_or_passenger(scheduler):
    """
    Random cost generation must not inspect
    elevator or passenger attributes.
    """
    elevator = Mock()
    passenger = Mock()

    scheduler.cost(elevator, passenger)

    assert elevator.mock_calls == []
    assert passenger.mock_calls == []


def test_cost_accepts_none_arguments(scheduler):
    """
    Neither elevator nor passenger is used
    when generating random costs.
    """
    result = scheduler.cost(None, None)

    assert isinstance(result, float)
    assert 0.0 <= result < 1.0


# ========================================================
# Seed reproducibility
# ========================================================

@pytest.mark.parametrize(
    "seed",
    [0, 1, 42, 123, 999]
)
def test_same_seed_produces_same_sequence(seed):
    """
    Two schedulers initialized with the same seed
    must generate identical random sequences.
    """
    scheduler1 = RandomScheduler(seed=seed)
    scheduler2 = RandomScheduler(seed=seed)

    costs1 = [
        scheduler1.cost(None, None)
        for _ in range(100)
    ]

    costs2 = [
        scheduler2.cost(None, None)
        for _ in range(100)
    ]

    assert costs1 == costs2


def test_different_seeds_produce_different_sequences():
    """
    Verify that different seeds generate
    different deterministic sequences.
    """
    scheduler1 = RandomScheduler(seed=42)
    scheduler2 = RandomScheduler(seed=123)

    costs1 = [
        scheduler1.cost(None, None)
        for _ in range(10)
    ]

    costs2 = [
        scheduler2.cost(None, None)
        for _ in range(10)
    ]

    assert costs1 != costs2


def test_scheduler_instances_have_independent_generators():
    """
    Advancing one scheduler's random generator
    must not affect another scheduler.
    """
    scheduler1 = RandomScheduler(seed=42)
    scheduler2 = RandomScheduler(seed=42)

    first1 = scheduler1.cost(None, None)
    first2 = scheduler2.cost(None, None)

    assert first1 == first2

    # Advance only scheduler1.
    scheduler1.cost(None, None)
    scheduler1.cost(None, None)

    expected_rng = random.Random(42)
    expected_rng.random()

    expected_next = expected_rng.random()

    actual_next = scheduler2.cost(None, None)

    assert actual_next == expected_next


# ========================================================
# Global random state isolation
# ========================================================

def test_constructor_does_not_modify_global_random_state():
    """
    Constructing RandomScheduler must not change
    Python's global random generator state.
    """
    original_state = random.getstate()

    try:
        random.seed(12345)
        expected_state = random.getstate()

        RandomScheduler(seed=42)

        assert random.getstate() == expected_state

    finally:
        random.setstate(original_state)


def test_cost_does_not_modify_global_random_state(scheduler):
    """
    Calling cost() must not change the global RNG.
    """
    original_state = random.getstate()

    try:
        random.seed(12345)
        expected_state = random.getstate()

        for _ in range(100):
            scheduler.cost(None, None)

        assert random.getstate() == expected_state

    finally:
        random.setstate(original_state)


def test_reset_does_not_modify_global_random_state(scheduler):
    """
    Resetting the scheduler must not change
    Python's global RNG.
    """
    original_state = random.getstate()

    try:
        random.seed(12345)
        expected_state = random.getstate()

        scheduler.reset()

        assert random.getstate() == expected_state

    finally:
        random.setstate(original_state)


# ========================================================
# Elevator selection
# ========================================================

def test_select_elevator_with_lowest_random_cost(
    scheduler, elevators, passenger
):
    """
    CostBasedScheduler must select the elevator
    receiving the smallest random cost.

    The expected costs are generated independently
    using the same seed.
    """
    expected_rng = random.Random(42)

    costs = [
        expected_rng.random()
        for _ in elevators
    ]

    expected_index = costs.index(min(costs))

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[expected_index]


def test_selection_advances_random_generator(
    scheduler, elevators, passenger
):
    """
    Each elevator evaluation consumes one random value.
    """
    expected_rng = random.Random(42)

    for _ in elevators:
        expected_rng.random()

    scheduler.select_elevator(passenger)

    assert scheduler.rng.getstate() == expected_rng.getstate()


def test_single_eligible_elevator(
    scheduler, mock_system, elevators, passenger
):
    """
    When only one elevator is eligible,
    that elevator must be selected.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[1]


def test_tie_selects_first_eligible(
    scheduler, mock_system, elevators, passenger,
    monkeypatch
):
    """
    If two random costs are equal, the inherited
    selection algorithm chooses the first eligible
    elevator.
    """
    monkeypatch.setattr(
        scheduler.rng,
        "random",
        lambda: 0.5
    )

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    assert scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_only_eligible_elevators_considered(
    scheduler, mock_system, elevators, passenger
):
    """
    Ineligible elevators must not be evaluated.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    expected_rng = random.Random(42)

    costs = [
        expected_rng.random(),
        expected_rng.random(),
    ]

    eligible = [
        elevators[1],
        elevators[2],
    ]

    expected = eligible[costs.index(min(costs))]

    assert scheduler.select_elevator(
        passenger
    ) is expected


def test_no_eligible_elevators(
    scheduler, mock_system, passenger
):
    """
    No eligible elevators must raise ValueError.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_no_eligible_elevators_does_not_consume_randomness(
    scheduler, mock_system, passenger
):
    """
    If there are no eligible elevators,
    no random values should be generated.
    """
    mock_system.eligible_elevators.return_value = []

    original_state = scheduler.rng.getstate()

    with pytest.raises(ValueError):
        scheduler.select_elevator(passenger)

    assert scheduler.rng.getstate() == original_state


# ========================================================
# Reset behavior
# ========================================================

def test_reset_reproduces_original_sequence(scheduler):
    """
    Resetting a seeded scheduler must reproduce
    its original random sequence.
    """
    original = [
        scheduler.cost(None, None)
        for _ in range(20)
    ]

    scheduler.reset()

    repeated = [
        scheduler.cost(None, None)
        for _ in range(20)
    ]

    assert repeated == original


def test_reset_creates_new_rng_instance(scheduler):
    """
    Reset replaces the existing random generator
    with a newly initialized generator.
    """
    original_rng = scheduler.rng

    scheduler.reset()

    assert scheduler.rng is not original_rng
    assert isinstance(scheduler.rng, random.Random)


def test_reset_preserves_seed(scheduler):
    """
    Reset must preserve the configured seed.
    """
    scheduler.reset()

    assert scheduler.seed == 42


def test_reset_preserves_system(scheduler, mock_system):
    """
    Reset must preserve the attached System reference.
    """
    scheduler.reset()

    assert scheduler.system is mock_system


def test_repeated_resets_are_reproducible(scheduler):
    """
    Multiple resets must reproduce the same
    initial random sequence.
    """
    sequences = []

    for _ in range(3):
        scheduler.reset()

        sequence = [
            scheduler.cost(None, None)
            for _ in range(10)
        ]

        sequences.append(sequence)

    assert sequences[0] == sequences[1] == sequences[2]


def test_reset_without_seed_creates_new_rng():
    """
    Resetting an unseeded scheduler creates
    a new independent random generator.

    No assertion is made about sequence inequality,
    because random sequences can theoretically match.
    """
    scheduler = RandomScheduler()

    original_rng = scheduler.rng

    scheduler.reset()

    assert scheduler.rng is not original_rng
    assert isinstance(scheduler.rng, random.Random)
    assert scheduler.seed is 0


# ========================================================
# State preservation
# ========================================================

def test_cost_does_not_modify_elevator_state(
    scheduler, elevators, passenger
):
    """
    Cost calculation must not modify elevator
    position or direction.
    """
    elevator = elevators[0]

    elevator.current_floor = 10
    elevator.direction = 1

    scheduler.cost(elevator, passenger)

    assert elevator.current_floor == 10
    assert elevator.direction == 1


def test_selection_does_not_register_passenger(
    scheduler, elevators, passenger
):
    """
    Passenger registration remains System's responsibility.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_selection_does_not_modify_elevator_state(
    scheduler, elevators, passenger
):
    """
    Elevator selection must not modify
    elevator positions or directions.
    """
    for i, elevator in enumerate(elevators):
        elevator.current_floor = i * 10
        elevator.direction = 0

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    scheduler.select_elevator(passenger)

    assert [
        (e.current_floor, e.direction)
        for e in elevators
    ] == original_states


# ========================================================
# Determinism with fixed seed
# ========================================================

def test_selection_reproducible_after_reset(
    scheduler, passenger
):
    """
    Repeating the same selection after reset
    must select the same elevator.
    """
    first = scheduler.select_elevator(passenger)

    scheduler.reset()

    second = scheduler.select_elevator(passenger)

    assert first is second


def test_independent_schedulers_same_seed_same_selection(
    mock_system, passenger
):
    """
    Two schedulers using the same seed and
    eligible elevator order must select
    the same elevator.
    """
    scheduler1 = RandomScheduler(seed=42)
    scheduler2 = RandomScheduler(seed=42)

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    selected1 = scheduler1.select_elevator(passenger)
    selected2 = scheduler2.select_elevator(passenger)

    assert selected1 is selected2
