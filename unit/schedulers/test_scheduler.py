from abc import ABC
import random
from unittest.mock import Mock

import pytest

from src.schedulers import get_scheduler, get_schedulers
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler
from src.schedulers.oldest_outstanding_request_scheduler import (
    OldestOutstandingRequestScheduler
)
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler
)
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)
from src.schedulers.estimated_total_time_scheduler import (
    EstimatedTotalTimeScheduler
)
from src.schedulers.estimated_max_wait_time_scheduler import (
    EstimatedMaxWaitTimeScheduler
)
from src.schedulers.estimated_total_wait_time_scheduler import (
    EstimatedTotalWaitTimeScheduler
)
from src.schedulers.passenger_count_onboard_scheduler import (
    PassengerCountOnboardScheduler
)
from src.schedulers.passenger_count_waiting_scheduler import (
    PassengerCountWaitingScheduler
)
from src.schedulers.passenger_count_total_scheduler import (
    PassengerCountTotalScheduler
)
from src.schedulers.fairness_boarding_order_scheduler import (
    FairnessBoardingOrderScheduler
)
from src.schedulers.random_scheduler import RandomScheduler


# ========================================================
# Registered schedulers
# ========================================================

REGISTERED_SCHEDULERS = [
    ("round_robin_scheduler", RoundRobinScheduler),
    (
        "oldest_outstanding_request_scheduler",
        OldestOutstandingRequestScheduler
    ),
    (
        "estimated_wait_time_scheduler",
        EstimatedWaitTimeScheduler
    ),
    (
        "estimated_travel_time_scheduler",
        EstimatedTravelTimeScheduler
    ),
    (
        "estimated_total_time_scheduler",
        EstimatedTotalTimeScheduler
    ),
    (
        "estimated_max_wait_time_scheduler",
        EstimatedMaxWaitTimeScheduler
    ),
    (
        "estimated_total_wait_time_scheduler",
        EstimatedTotalWaitTimeScheduler
    ),
    (
        "passenger_count_onboard_scheduler",
        PassengerCountOnboardScheduler
    ),
    (
        "passenger_count_waiting_scheduler",
        PassengerCountWaitingScheduler
    ),
    (
        "passenger_count_total_scheduler",
        PassengerCountTotalScheduler
    ),
    (
        "fairness_boarding_order_scheduler",
        FairnessBoardingOrderScheduler
    ),
    ("random_scheduler", RandomScheduler),
]


COST_BASED_SCHEDULERS = [
    OldestOutstandingRequestScheduler,
    EstimatedWaitTimeScheduler,
    EstimatedTravelTimeScheduler,
    EstimatedTotalTimeScheduler,
    EstimatedMaxWaitTimeScheduler,
    EstimatedTotalWaitTimeScheduler,
    PassengerCountOnboardScheduler,
    PassengerCountWaitingScheduler,
    PassengerCountTotalScheduler,
    FairnessBoardingOrderScheduler,
    RandomScheduler,
]


STATELESS_COST_BASED_SCHEDULERS = [
    cls for cls in COST_BASED_SCHEDULERS
    if cls is not RandomScheduler
]


PASSENGER_COUNT_SCHEDULERS = [
    PassengerCountOnboardScheduler,
    PassengerCountWaitingScheduler,
    PassengerCountTotalScheduler,
]


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def mock_system():
    """
    Create a mocked System with three elevators.

    Schedulers receive the System reference through
    set_system() rather than their constructors.
    """
    system = Mock()

    system.elevators = [
        Mock(id=0),
        Mock(id=1),
        Mock(id=2),
    ]

    system.eligible_elevators.return_value = system.elevators
    system.current_time = 0

    return system


# ========================================================
# Registry lookup
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_valid_scheduler(name, expected_class):
    """
    Every registered name must resolve to its
    corresponding implementation class.
    """
    result = get_scheduler(name)

    assert result is expected_class
    assert issubclass(result, BaseScheduler)


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_returns_class(name, expected_class):
    """
    Registry lookup returns classes, not instances.
    """
    result = get_scheduler(name)

    assert isinstance(result, type)
    assert result is expected_class


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_repeated_scheduler_lookup(name, expected_class):
    """
    Repeated lookup must return the same class object.
    """
    first = get_scheduler(name)
    second = get_scheduler(name)

    assert first is second
    assert first is expected_class


# ========================================================
# Invalid scheduler names
# ========================================================

@pytest.mark.parametrize(
    "name",
    [
        "invalid_scheduler",
        "nearest_elevator_scheduler",
        "round_robin",
        "estimated_wait_time",
        "estimated_travel_time",
        "estimated_total_time",
        "estimated_max_wait_time",
        "estimated_total_wait_time",
        "passenger_count_onboard",
        "passenger_count_waiting",
        "passenger_count_total",
        "fairness_boarding_order",
        "random",
        "RandomScheduler",
        "cost_based_scheduler",
        "CostBasedScheduler",
        "RoundRobinScheduler",
        "EstimatedWaitTimeScheduler",
        "EstimatedTravelTimeScheduler",
        "EstimatedTotalTimeScheduler",
        "EstimatedMaxWaitTimeScheduler",
        "EstimatedTotalWaitTimeScheduler",
        "PassengerCountOnboardScheduler",
        "PassengerCountWaitingScheduler",
        "PassengerCountTotalScheduler",
        "FairnessBoardingOrderScheduler",
        "LeastRecentlyAssignedScheduler",
        "least_recently_assigned_scheduler",
        "oldest_outstanding_request",
        "OldestOutstandingRequestScheduler",
        "onboard_passenger_count_scheduler",
        "waiting_passenger_count_scheduler",
        "passenger_boarding_order_scheduler",
        "",
        None,
        123,
    ]
)
def test_get_invalid_scheduler(name):
    """
    Unknown names must return None.

    The old provisional boarding-order scheduler name
    must not resolve after the rename.
    """
    assert get_scheduler(name) is None


@pytest.mark.parametrize(
    "name",
    [
        "ROUND_ROBIN_SCHEDULER",
        "round_robin_scheduler ",
        " round_robin_scheduler",
        "round-robin-scheduler",

        "ESTIMATED_WAIT_TIME_SCHEDULER",
        "estimated_wait_time_scheduler ",
        "estimated-wait-time-scheduler",

        "PASSENGER_COUNT_ONBOARD_SCHEDULER",
        "passenger_count_onboard_scheduler ",
        "passenger-count-onboard-scheduler",

        "PASSENGER_COUNT_WAITING_SCHEDULER",
        "passenger_count_waiting_scheduler ",
        "passenger-count-waiting-scheduler",

        "PASSENGER_COUNT_TOTAL_SCHEDULER",
        "passenger_count_total_scheduler ",
        "passenger-count-total-scheduler",

        "FAIRNESS_BOARDING_ORDER_SCHEDULER",
        "Fairness_Boarding_Order_Scheduler",
        "fairness_boarding_order_scheduler ",
        " fairness_boarding_order_scheduler",
        "fairness-boarding-order-scheduler",
        "OLDEST_OUTSTANDING_REQUEST_SCHEDULER",
        "oldest_outstanding_request_scheduler ",
        " oldest_outstanding_request_scheduler",
        "oldest-outstanding-request-scheduler",
        "RANDOM_SCHEDULER",
        "Random_Scheduler",
        "random_scheduler ",
        " random_scheduler",
        "random-scheduler",
    ]
)
def test_scheduler_name_is_exact(name):
    """
    Names require exact spelling and capitalization.
    """
    assert get_scheduler(name) is None


# ========================================================
# Scheduler construction
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_can_be_instantiated(
    mock_system,
    name,
    expected_class
):
    """
    All registered schedulers must support construction
    without System and deferred attachment.
    """
    scheduler_class = get_scheduler(name)

    scheduler = scheduler_class()

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    assert isinstance(scheduler, expected_class)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_scheduler_does_not_instantiate(
    monkeypatch,
    name,
    expected_class
):
    """
    Registry lookup must never invoke a constructor.
    """

    def fail_if_called(self):
        raise AssertionError(
            "Scheduler constructor should not be called"
        )

    monkeypatch.setattr(
        expected_class,
        "__init__",
        fail_if_called
    )

    assert get_scheduler(name) is expected_class


# ========================================================
# Cost-based scheduler inheritance
# ========================================================

@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_inheritance(scheduler_class):
    """
    Every concrete cost-based scheduler inherits
    CostBasedScheduler and BaseScheduler.
    """
    assert issubclass(scheduler_class, CostBasedScheduler)
    assert issubclass(scheduler_class, BaseScheduler)


@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_inherited_selection(
    scheduler_class
):
    """
    All cost-based schedulers reuse the shared
    minimum-cost elevator selection algorithm.
    """
    scheduler = scheduler_class()

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


@pytest.mark.parametrize(
    "scheduler_class",
    COST_BASED_SCHEDULERS
)
def test_cost_based_scheduler_implements_cost(scheduler_class):
    """
    Every concrete scheduler must implement cost().
    """
    scheduler = scheduler_class()

    assert scheduler.cost.__func__ is scheduler_class.cost
    assert scheduler.cost.__func__ is not CostBasedScheduler.cost


# ========================================================
# Stateful schedulers
# ========================================================

def test_round_robin_initial_index(mock_system):
    """
    Round-robin scheduling starts at index zero.
    """
    scheduler = RoundRobinScheduler()
    scheduler.set_system(mock_system)

    assert scheduler.next_elevator == 0


def test_round_robin_reset(mock_system):
    """
    Reset restores the initial round-robin index.
    """
    scheduler = RoundRobinScheduler()
    scheduler.set_system(mock_system)

    scheduler.next_elevator = 2
    scheduler.reset()

    assert scheduler.next_elevator == 0


# ========================================================
# EstimatedTotalTimeScheduler multiple inheritance
# ========================================================

def test_total_time_scheduler_inheritance():
    """
    Total-time scheduling inherits waiting-time
    and travel-time estimation.
    """
    assert issubclass(
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler
    )

    assert issubclass(
        EstimatedTotalTimeScheduler,
        EstimatedTravelTimeScheduler
    )


def test_total_time_scheduler_method_resolution_order():
    """
    Verify the expected multiple-inheritance hierarchy.
    """
    assert EstimatedTotalTimeScheduler.__mro__ == (
        EstimatedTotalTimeScheduler,
        EstimatedWaitTimeScheduler,
        EstimatedTravelTimeScheduler,
        CostBasedScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_total_time_scheduler_inherited_methods():
    """
    Verify that methods resolve to their intended
    implementation classes.
    """
    scheduler = EstimatedTotalTimeScheduler()

    assert (
        scheduler.estimate_wait_time.__func__
        is EstimatedWaitTimeScheduler.estimate_wait_time
    )

    assert (
        scheduler.estimate_travel_time.__func__
        is EstimatedTravelTimeScheduler.estimate_travel_time
    )

    assert (
        scheduler.cost.__func__
        is EstimatedTotalTimeScheduler.cost
    )


# ========================================================
# PassengerCountTotalScheduler multiple inheritance
# ========================================================

def test_passenger_count_total_scheduler_inheritance():
    """
    Total passenger-count scheduling inherits from
    onboard and waiting passenger-count schedulers.
    """
    assert issubclass(
        PassengerCountTotalScheduler,
        PassengerCountOnboardScheduler
    )

    assert issubclass(
        PassengerCountTotalScheduler,
        PassengerCountWaitingScheduler
    )


def test_passenger_count_total_scheduler_method_resolution_order():
    """
    Verify the diamond inheritance hierarchy.
    """
    assert PassengerCountTotalScheduler.__mro__ == (
        PassengerCountTotalScheduler,
        PassengerCountOnboardScheduler,
        PassengerCountWaitingScheduler,
        CostBasedScheduler,
        BaseScheduler,
        ABC,
        object
    )


def test_passenger_count_total_scheduler_implements_cost():
    """
    Total passenger-count scheduling overrides cost()
    but inherits minimum-cost selection.
    """
    scheduler = PassengerCountTotalScheduler()

    assert (
        scheduler.cost.__func__
        is PassengerCountTotalScheduler.cost
    )

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


# ========================================================
# Passenger-count normalization
# ========================================================

@pytest.mark.parametrize(
    "scheduler_class",
    PASSENGER_COUNT_SCHEDULERS
)
def test_passenger_count_normalization_defaults_true(
    scheduler_class
):
    """
    All passenger-count schedulers normalize by default.
    """
    scheduler = scheduler_class()

    assert scheduler.normalize is True


@pytest.mark.parametrize(
    "scheduler_class",
    PASSENGER_COUNT_SCHEDULERS
)
@pytest.mark.parametrize("normalize", [True, False])
def test_passenger_count_normalization_flag(
    scheduler_class,
    normalize
):
    """
    Each passenger-count scheduler accepts both
    normalization configurations.
    """
    scheduler = scheduler_class(normalize=normalize)

    assert scheduler.normalize is normalize


# ========================================================
# FairnessBoardingOrderScheduler integration
# ========================================================

def test_fairness_scheduler_registry_lookup():
    """
    The fairness scheduler must resolve through
    the scheduler registry.
    """
    assert get_scheduler(
        "fairness_boarding_order_scheduler"
    ) is FairnessBoardingOrderScheduler


def test_fairness_scheduler_inheritance():
    """
    FairnessBoardingOrderScheduler is a concrete
    cost-based scheduler.
    """
    assert issubclass(
        FairnessBoardingOrderScheduler,
        CostBasedScheduler
    )

    assert issubclass(
        FairnessBoardingOrderScheduler,
        BaseScheduler
    )


def test_fairness_scheduler_inherited_selection():
    """
    Fairness scheduling inherits the common
    minimum-cost selection algorithm.
    """
    scheduler = FairnessBoardingOrderScheduler()

    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_fairness_scheduler_implements_cost():
    """
    Fairness scheduling implements its own cost().
    """
    scheduler = FairnessBoardingOrderScheduler()

    assert (
        scheduler.cost.__func__
        is FairnessBoardingOrderScheduler.cost
    )


def test_fairness_scheduler_attachment(mock_system):
    """
    Fairness scheduler construction and System
    attachment are separate operations.
    """
    scheduler = FairnessBoardingOrderScheduler()

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_fairness_scheduler_reset_preserves_system(mock_system):
    """
    Reset must preserve the System reference.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    scheduler.reset()

    assert scheduler.system is mock_system


def test_fairness_scheduler_reset_is_idempotent(mock_system):
    """
    Repeated resets must preserve scheduler state.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


def test_fairness_scheduler_rejects_second_system(mock_system):
    """
    A scheduler cannot be attached to two different
    System instances.
    """
    scheduler = FairnessBoardingOrderScheduler()
    scheduler.set_system(mock_system)

    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_fairness_scheduler_old_name_not_registered():
    """
    The previous provisional scheduler name
    must no longer resolve.
    """
    assert get_scheduler(
        "passenger_boarding_order_scheduler"
    ) is None


# ========================================================
# Reset interface
# ========================================================

@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_has_reset(
    mock_system,
    name,
    expected_class
):
    """
    Every registered scheduler must support reset().
    """
    scheduler = get_scheduler(name)()
    scheduler.set_system(mock_system)

    assert isinstance(scheduler, expected_class)
    assert callable(scheduler.reset)

    scheduler.reset()


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_scheduler_reset_preserves_system(
    mock_system,
    name,
    expected_class
):
    """
    Reset must preserve the attached System reference.
    """
    scheduler = expected_class()
    scheduler.set_system(mock_system)

    scheduler.reset()

    assert scheduler.system is mock_system


@pytest.mark.parametrize(
    "scheduler_class",
    STATELESS_COST_BASED_SCHEDULERS
)
def test_stateless_scheduler_reset_is_noop(
    mock_system,
    scheduler_class
):
    """
    Stateless cost-based schedulers preserve
    configuration when reset is called.
    """
    scheduler = scheduler_class()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.reset()

    assert scheduler.__dict__ == original_state


def test_reset_does_not_modify_elevators(mock_system):
    """
    Scheduler reset must not modify elevator state.
    """
    for _, scheduler_class in REGISTERED_SCHEDULERS:
        scheduler = scheduler_class()
        scheduler.set_system(mock_system)
        scheduler.reset()

    for elevator in mock_system.elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


# ========================================================
# get_schedulers()
# ========================================================

def test_get_schedulers_empty_list():
    """
    An empty input produces an empty output.
    """
    assert get_schedulers([]) == []


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_get_schedulers_single_name(name, expected_class):
    """
    A single name resolves to a single class.
    """
    assert get_schedulers([name]) == [expected_class]


def test_get_schedulers_all_registered_in_order():
    """
    Batch lookup preserves the original input order.
    """
    names = [
        name
        for name, _ in REGISTERED_SCHEDULERS
    ]

    expected = [
        scheduler_class
        for _, scheduler_class in REGISTERED_SCHEDULERS
    ]

    assert get_schedulers(names) == expected


def test_get_schedulers_preserves_reversed_order():
    """
    Batch lookup must not sort scheduler names.
    """
    reversed_entries = list(reversed(REGISTERED_SCHEDULERS))

    names = [
        name for name, _ in reversed_entries
    ]

    expected = [
        scheduler_class
        for _, scheduler_class in reversed_entries
    ]

    assert get_schedulers(names) == expected


def test_get_schedulers_preserves_duplicates():
    """
    Duplicate names produce duplicate class references.
    """
    names = [
        "round_robin_scheduler",
        "fairness_boarding_order_scheduler",
        "round_robin_scheduler",
    ]

    result = get_schedulers(names)

    assert result == [
        RoundRobinScheduler,
        FairnessBoardingOrderScheduler,
        RoundRobinScheduler,
    ]

    assert result[0] is result[2]


@pytest.mark.parametrize(
    "invalid_name",
    ["unknown", "", None, 123]
)
def test_get_schedulers_preserves_invalid_positions(
    invalid_name
):
    """
    Invalid names produce None without shifting
    the positions of valid scheduler classes.
    """
    names = [
        "round_robin_scheduler",
        invalid_name,
        "fairness_boarding_order_scheduler",
    ]

    assert get_schedulers(names) == [
        RoundRobinScheduler,
        None,
        FairnessBoardingOrderScheduler,
    ]


def test_get_schedulers_returns_classes_not_instances():
    """
    Batch lookup returns classes, not instances.
    """
    result = get_schedulers([
        "estimated_max_wait_time_scheduler",
        "fairness_boarding_order_scheduler",
    ])

    assert result == [
        EstimatedMaxWaitTimeScheduler,
        FairnessBoardingOrderScheduler,
    ]

    assert all(
        isinstance(scheduler_class, type)
        for scheduler_class in result
    )


def test_get_schedulers_does_not_instantiate(monkeypatch):
    """
    Batch lookup must not invoke constructors.
    """

    def fail_if_called(self):
        raise AssertionError(
            "Unexpected scheduler construction"
        )

    monkeypatch.setattr(
        FairnessBoardingOrderScheduler,
        "__init__",
        fail_if_called
    )

    assert get_schedulers([
        "fairness_boarding_order_scheduler"
    ]) == [FairnessBoardingOrderScheduler]


def test_get_schedulers_matches_individual_lookup():
    """
    Batch lookup is equivalent to calling
    get_scheduler() for each name.
    """
    names = [
        "estimated_total_wait_time_scheduler",
        "fairness_boarding_order_scheduler",
        "missing_scheduler",
        "oldest_outstanding_request_scheduler",
    ]

    expected = [
        get_scheduler(name)
        for name in names
    ]

    assert get_schedulers(names) == expected


def test_get_schedulers_does_not_modify_input():
    """
    Batch lookup must not mutate the input list.
    """
    names = [
        "round_robin_scheduler",
        "fairness_boarding_order_scheduler",
    ]

    original = names.copy()

    get_schedulers(names)

    assert names == original


# ========================================================
# Registry consistency
# ========================================================

def test_registered_scheduler_names_are_unique():
    """
    Every scheduler has a unique registry name.
    """
    names = [
        name for name, _ in REGISTERED_SCHEDULERS
    ]

    assert len(names) == len(set(names))


def test_registered_scheduler_classes_are_unique():
    """
    Every registry entry maps to a distinct class.
    """
    classes = [
        scheduler_class
        for _, scheduler_class in REGISTERED_SCHEDULERS
    ]

    assert len(classes) == len(set(classes))


def test_all_registered_schedulers_are_concrete():
    """
    Abstract scheduler classes must not be registered.
    """
    for _, scheduler_class in REGISTERED_SCHEDULERS:
        assert not scheduler_class.__abstractmethods__


def test_cost_based_scheduler_not_registered():
    """
    CostBasedScheduler is abstract and cannot be
    selected directly by name.
    """
    assert get_scheduler("cost_based_scheduler") is None


@pytest.mark.parametrize(
    "name,expected_class",
    REGISTERED_SCHEDULERS
)
def test_registered_scheduler_starts_unattached(
    name,
    expected_class
):
    """
    Every registered scheduler starts without System.
    """
    scheduler = get_scheduler(name)()

    assert isinstance(scheduler, expected_class)
    assert scheduler.system is None


def test_registry_scheduler_attachment_rejects_second_system(
    mock_system
):
    """
    An attached scheduler cannot switch Systems.
    """
    scheduler = get_scheduler("round_robin_scheduler")()
    scheduler.set_system(mock_system)

    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


# ========================================================
# RandomScheduler integration and reproducibility
# ========================================================

def test_random_scheduler_registry_lookup():
    assert get_scheduler("random_scheduler") is RandomScheduler


def test_random_scheduler_is_cost_based():
    assert issubclass(RandomScheduler, CostBasedScheduler)
    assert issubclass(RandomScheduler, BaseScheduler)
    assert RandomScheduler.cost is not CostBasedScheduler.cost
    assert (
        RandomScheduler.select_elevator
        is CostBasedScheduler.select_elevator
    )


def test_random_scheduler_starts_unattached():
    scheduler = RandomScheduler(seed=42)
    assert scheduler.system is None
    assert scheduler.seed == 42


def test_random_scheduler_cost_in_range():
    scheduler = RandomScheduler(seed=42)
    elevator = Mock()
    passenger = Mock()
    costs = [scheduler.cost(elevator, passenger) for _ in range(100)]
    assert all(isinstance(value, float) for value in costs)
    assert all(0.0 <= value < 1.0 for value in costs)
    assert len(set(costs)) > 1


def test_random_scheduler_seeded_sequence_matches_python_rng():
    scheduler = RandomScheduler(seed=42)
    expected_rng = random.Random(42)
    actual = [scheduler.cost(Mock(), Mock()) for _ in range(10)]
    expected = [expected_rng.random() for _ in range(10)]
    assert actual == expected


def test_random_scheduler_same_seed_reproducible():
    first = RandomScheduler(seed=123)
    second = RandomScheduler(seed=123)
    assert [first.cost(None, None) for _ in range(10)] == [
        second.cost(None, None) for _ in range(10)
    ]


def test_random_scheduler_reset_replays_seeded_sequence(mock_system):
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)
    before = [scheduler.cost(None, None) for _ in range(10)]
    scheduler.reset()
    after = [scheduler.cost(None, None) for _ in range(10)]
    assert before == after
    assert scheduler.system is mock_system
    assert scheduler.seed == 42


def test_random_scheduler_reset_reinitializes_rng(mock_system):
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)
    old_rng = scheduler.rng
    scheduler.reset()
    assert scheduler.rng is not old_rng
    assert scheduler.system is mock_system


def test_random_scheduler_does_not_change_global_rng():
    random.seed(1234)
    expected = random.Random(1234).random()
    scheduler = RandomScheduler(seed=42)
    scheduler.cost(None, None)
    scheduler.reset()
    assert random.random() == expected


def test_random_scheduler_selection_uses_lowest_draw(mock_system):
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)
    expected_rng = random.Random(42)
    draws = [expected_rng.random() for _ in mock_system.elevators]
    selected = scheduler.select_elevator(Mock())
    assert selected is mock_system.elevators[draws.index(min(draws))]


def test_random_scheduler_batch_lookup():
    assert get_schedulers([
        "random_scheduler",
        "round_robin_scheduler",
        "random_scheduler",
    ]) == [RandomScheduler, RoundRobinScheduler, RandomScheduler]


def test_random_scheduler_rejects_second_system(mock_system):
    scheduler = RandomScheduler(seed=42)
    scheduler.set_system(mock_system)
    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())
    assert scheduler.system is mock_system


# ========================================================
# OldestOutstandingRequestScheduler registry integration
# ========================================================

def test_oldest_outstanding_request_registry_lookup():
    assert get_scheduler(
        "oldest_outstanding_request_scheduler"
    ) is OldestOutstandingRequestScheduler


def test_oldest_outstanding_request_old_name_not_registered():
    assert get_scheduler("least_recently_assigned_scheduler") is None


def test_oldest_outstanding_request_inherits_cost_selection():
    scheduler = OldestOutstandingRequestScheduler()
    assert isinstance(scheduler, CostBasedScheduler)
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )
    assert (
        scheduler.cost.__func__
        is OldestOutstandingRequestScheduler.cost
    )


def test_oldest_outstanding_request_starts_unattached():
    scheduler = OldestOutstandingRequestScheduler()
    assert scheduler.system is None
    assert "assignment_count" not in scheduler.__dict__
    assert "last_assigned" not in scheduler.__dict__


def test_oldest_outstanding_request_reset_preserves_system(mock_system):
    scheduler = OldestOutstandingRequestScheduler()
    scheduler.set_system(mock_system)
    original_state = scheduler.__dict__.copy()
    scheduler.reset()
    assert scheduler.system is mock_system
    assert scheduler.__dict__ == original_state


def test_oldest_outstanding_request_batch_lookup():
    assert get_schedulers([
        "oldest_outstanding_request_scheduler",
        "random_scheduler",
    ]) == [OldestOutstandingRequestScheduler, RandomScheduler]
