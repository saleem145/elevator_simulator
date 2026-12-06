
from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.weighted_cost_based_scheduler import (
    WeightedCostBasedScheduler,
)
from src.schedulers.estimated_wait_time_scheduler import (
    EstimatedWaitTimeScheduler,
)
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler,
)
from src.schedulers.waiting_passenger_count_scheduler import (
    WaitingPassengerCountScheduler,
)


# ========================================================
# Constants
# ========================================================

def make_components():
    """Create fresh, unattached cost-based scheduler instances."""
    return [
        EstimatedWaitTimeScheduler(),
        EstimatedTravelTimeScheduler(),
        WaitingPassengerCountScheduler(),
    ]

DEFAULT_WEIGHTS = [1.0, 0.5, 2.0]


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    The weighted scheduler delegates cost calculations
    to component schedulers, so real Elevator objects
    are unnecessary for these isolated tests.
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
    Individual tests may override eligibility.
    """
    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators
    system.current_time = 100

    return system


@pytest.fixture
def passenger():
    """
    Create an incoming passenger request.

    Component cost methods are mocked in most tests,
    so no specific passenger attributes are required.
    """
    return Mock(id="NEW")


@pytest.fixture
def scheduler():
    """
    Construct a weighted scheduler without System.

    System attachment is performed separately through
    set_system(), following the new scheduler lifecycle.
    """
    return WeightedCostBasedScheduler(
        schedulers=make_components(),
        weights=DEFAULT_WEIGHTS,
    )


@pytest.fixture
def attached_scheduler(scheduler, mock_system):
    """
    Attach the weighted scheduler to System.

    All component schedulers should receive the
    same System reference.
    """
    scheduler.set_system(mock_system)
    return scheduler


# ========================================================
# Helper functions
# ========================================================

def configure_component_costs(scheduler, costs, monkeypatch):
    """
    Replace each component's cost() method with a mock.

    Args:
        scheduler:
            WeightedCostBasedScheduler instance.

        costs:
            List of dictionaries.

            Each dictionary maps elevator ID to the
            cost produced by one component scheduler.

        monkeypatch:
            Pytest monkeypatch fixture.

    Returns:
        List of mocked component cost methods.

    Example:

        costs = [
            {0: 10, 1: 5, 2: 20},
            {0: 4, 1: 8, 2: 6},
            {0: 2, 1: 3, 2: 1},
        ]
    """
    assert len(costs) == len(scheduler.schedulers)

    mocks = []

    for component, cost_map in zip(
        scheduler.schedulers,
        costs
    ):
        mock_cost = Mock(
            side_effect=lambda e, p, m=cost_map: m[e.id]
        )

        monkeypatch.setattr(
            component,
            "cost",
            mock_cost
        )

        mocks.append(mock_cost)

    return mocks


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler):
    """
    Verify that construction stores component objects,
    weights, and their original identities.

    System should initially be None.
    """
    assert isinstance(
        scheduler,
        WeightedCostBasedScheduler
    )

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is None

    assert scheduler.weights == DEFAULT_WEIGHTS

    assert len(scheduler.schedulers) == 3


def test_component_scheduler_types(scheduler):
    """
    Verify supplied components retain their concrete types.
    """
    assert isinstance(
        scheduler.schedulers[0],
        EstimatedWaitTimeScheduler
    )

    assert isinstance(
        scheduler.schedulers[1],
        EstimatedTravelTimeScheduler
    )

    assert isinstance(
        scheduler.schedulers[2],
        WaitingPassengerCountScheduler
    )


def test_component_schedulers_initially_unattached(scheduler):
    """
    Component schedulers must not have a System
    reference before set_system() is called.
    """
    for component in scheduler.schedulers:
        assert component.system is None


def test_components_are_distinct_instances(scheduler):
    """
    Verify that each component scheduler is
    distinct objects supplied by the caller.
    """
    assert len({
        id(component)
        for component in scheduler.schedulers
    }) == 3


def test_inherits_select_elevator(scheduler):
    """
    Verify that elevator selection is inherited
    from CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_cost(scheduler):
    """
    Verify that WeightedCostBasedScheduler provides
    its own concrete cost() implementation.
    """
    assert (
        scheduler.cost.__func__
        is WeightedCostBasedScheduler.cost
    )


# ========================================================
# Constructor validation
# ========================================================

def test_empty_scheduler_list():
    """
    A weighted scheduler requires at least one
    component scheduler.
    """
    with pytest.raises(
        ValueError,
        match="At least one scheduler is required"
    ):
        WeightedCostBasedScheduler([], [])


@pytest.mark.parametrize(
    "num_components,weights",
    [
        (1, []),
        (1, [1.0, 2.0]),
        (3, [1.0]),
    ]
)
def test_constructor_rejects_mismatched_lengths(
    num_components, weights
):
    """Scheduler and weight counts must match."""
    components = make_components()[:num_components]
    with pytest.raises(
        ValueError,
        match="Schedulers and weights must have equal lengths"
    ):
        WeightedCostBasedScheduler(components, weights)


@pytest.mark.parametrize(
    "invalid_component",
    ["estimated_wait_time_scheduler", None, object(),
     EstimatedWaitTimeScheduler]
)
def test_constructor_rejects_non_instance(invalid_component):
    """Names, classes, and arbitrary objects are not components."""
    with pytest.raises(TypeError, match="CostBasedScheduler instances"):
        WeightedCostBasedScheduler([invalid_component], [1.0])


def test_constructor_rejects_non_cost_based_scheduler():
    """Round-robin is not a cost-based scheduler."""
    from src.schedulers.round_robin_scheduler import RoundRobinScheduler

    with pytest.raises(TypeError, match="CostBasedScheduler instances"):
        WeightedCostBasedScheduler([RoundRobinScheduler()], [1.0])


def test_constructor_accepts_nested_weighted_scheduler():
    """A nested weighted component is valid when it is acyclic."""
    inner = WeightedCostBasedScheduler(
        [EstimatedWaitTimeScheduler()], [1.0]
    )
    outer = WeightedCostBasedScheduler([inner], [2.0])
    assert outer.schedulers[0] is inner


def test_constructor_accepts_duplicate_component_objects():
    """Duplicate references are retained, not reconstructed."""
    component = EstimatedWaitTimeScheduler()
    combined = WeightedCostBasedScheduler(
        [component, component], [1.0, 2.0]
    )
    assert combined.schedulers[0] is component
    assert combined.schedulers[1] is component


# ========================================================
# Weight validation
# ========================================================

@pytest.mark.parametrize(
    "weight",
    [
        -1,
        -0.1,
        float("nan"),
        float("inf"),
        float("-inf"),
    ]
)
def test_rejects_invalid_numeric_weights(weight):
    """
    Negative, NaN, and infinite weights are invalid.
    """
    with pytest.raises(
        ValueError,
        match="Weights must be finite and nonnegative"
    ):
        WeightedCostBasedScheduler(
            [EstimatedWaitTimeScheduler()],
            [weight]
        )


@pytest.mark.parametrize(
    "weight",
    [
        True,
        False,
        None,
        "1.0",
        [],
        {},
    ]
)
def test_rejects_nonnumeric_weights(weight):
    """
    Weights must be numeric.

    Booleans are explicitly rejected even though
    bool is a subclass of int in Python.
    """
    with pytest.raises(
        TypeError,
        match="Weights must be numeric"
    ):
        WeightedCostBasedScheduler(
            [EstimatedWaitTimeScheduler()],
            [weight]
        )


@pytest.mark.parametrize(
    "weights",
    [
        [0.0, 0.0, 0.0],
        [1.0, 1.0, 1.0],
        [0.25, 0.5, 0.25],
        [10.0, 20.0, 30.0],
    ]
)
def test_accepts_valid_weights(weights):
    """
    Weights need not sum to one.

    Zero weights are permitted.
    """
    scheduler = WeightedCostBasedScheduler(
        make_components(),
        weights
    )

    assert scheduler.weights == weights


def test_weights_are_copied():
    """
    Verify that modifying the caller's weight list
    does not change scheduler configuration.
    """
    weights = [1.0, 2.0, 3.0]

    scheduler = WeightedCostBasedScheduler(
        make_components(),
        weights
    )

    weights[0] = 100.0

    assert scheduler.weights == [1.0, 2.0, 3.0]


def test_component_list_is_copied():
    """
    Verify that modifying the original component list
    does not change the weighted scheduler's components.
    """
    components = make_components()
    original_components = components.copy()

    scheduler = WeightedCostBasedScheduler(
        components,
        DEFAULT_WEIGHTS
    )

    components[0] = EstimatedWaitTimeScheduler()

    assert all(
        actual is expected
        for actual, expected in zip(
            scheduler.schedulers,
            original_components
        )
    )


# ========================================================
# System attachment
# ========================================================

def test_set_system_attaches_parent(
    scheduler,
    mock_system
):
    """
    Verify that set_system() attaches the System
    to the weighted scheduler itself.
    """
    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_attaches_all_components(
    scheduler,
    mock_system
):
    """
    Verify that all component schedulers receive
    the same System reference.
    """
    scheduler.set_system(mock_system)

    for component in scheduler.schedulers:
        assert component.system is mock_system


def test_set_system_calls_each_component_once(
    scheduler,
    mock_system,
    monkeypatch
):
    """
    Verify that set_system() is propagated to
    every component exactly once.
    """
    mocks = []

    for component in scheduler.schedulers:
        original = component.set_system

        mock_set_system = Mock(side_effect=original)

        monkeypatch.setattr(
            component,
            "set_system",
            mock_set_system
        )

        mocks.append(mock_set_system)

    scheduler.set_system(mock_system)

    for mock_set_system in mocks:
        mock_set_system.assert_called_once_with(
            mock_system
        )


def test_set_system_is_idempotent(
    attached_scheduler,
    mock_system,
    monkeypatch
):
    """
    Reattaching the same System must not reset
    or reattach component schedulers.
    """
    mocks = []

    for component in attached_scheduler.schedulers:
        mock_set_system = Mock()

        monkeypatch.setattr(
            component,
            "set_system",
            mock_set_system
        )

        mocks.append(mock_set_system)

    attached_scheduler.set_system(mock_system)

    for mock_set_system in mocks:
        mock_set_system.assert_not_called()


def test_set_system_rejects_different_system(
    attached_scheduler
):
    """
    A scheduler already attached to one System
    cannot be attached to another.
    """
    another_system = Mock()

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        attached_scheduler.set_system(another_system)


def test_set_system_rejects_none(scheduler):
    """
    System cannot be None.

    Validation is inherited from BaseScheduler.
    """
    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)


def test_set_system_rejects_component_attached_elsewhere():
    """
    A component already attached to another System
    cannot be incorporated into a different System.

    Validation must occur before attaching the parent.
    """
    component = EstimatedWaitTimeScheduler()
    first_system = Mock()
    second_system = Mock()
    component.set_system(first_system)

    combined = WeightedCostBasedScheduler([component], [1.0])

    with pytest.raises(ValueError, match="already attached"):
        combined.set_system(second_system)

    assert combined.system is None
    assert component.system is first_system


# ========================================================
# Weighted cost calculation
# ========================================================

def test_weighted_cost_calculation(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify the weighted sum.

    Component costs:
        Wait time: 10
        Travel time: 20
        Waiting count: 3

    Weights:
        1.0, 0.5, 2.0

    Expected:
        1.0*10 + 0.5*20 + 2.0*3 = 26
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 10},
            {0: 20},
            {0: 3},
        ],
        monkeypatch
    )

    result = attached_scheduler.cost(
        elevators[0],
        passenger
    )

    assert result == pytest.approx(26.0)


def test_zero_weights_skip_components(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Components with zero weight must not have
    their cost() methods called.
    """
    attached_scheduler.set_weights(
        [1.0, 0.0, 0.0]
    )

    mocks = configure_component_costs(
        attached_scheduler,
        [
            {0: 10},
            {0: 20},
            {0: 30},
        ],
        monkeypatch
    )

    result = attached_scheduler.cost(
        elevators[0],
        passenger
    )

    assert result == 10.0

    mocks[0].assert_called_once_with(
        elevators[0],
        passenger
    )

    mocks[1].assert_not_called()
    mocks[2].assert_not_called()


def test_all_zero_weights_return_zero(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    When every weight is zero, total cost is zero
    and no component cost is evaluated.
    """
    attached_scheduler.set_weights(
        [0.0, 0.0, 0.0]
    )

    mocks = configure_component_costs(
        attached_scheduler,
        [
            {0: 10},
            {0: 20},
            {0: 30},
        ],
        monkeypatch
    )

    assert attached_scheduler.cost(
        elevators[0],
        passenger
    ) == 0.0

    for mock_cost in mocks:
        mock_cost.assert_not_called()


def test_cost_calls_each_component_once(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Every enabled component should be evaluated
    exactly once for each cost calculation.
    """
    mocks = configure_component_costs(
        attached_scheduler,
        [
            {0: 10},
            {0: 20},
            {0: 30},
        ],
        monkeypatch
    )

    attached_scheduler.cost(
        elevators[0],
        passenger
    )

    for mock_cost in mocks:
        mock_cost.assert_called_once_with(
            elevators[0],
            passenger
        )


def test_cost_does_not_call_component_selection(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Weighted cost evaluation must call component
    cost() methods, not select_elevator().

    Eligibility is evaluated once by the parent
    CostBasedScheduler.
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 10},
            {0: 20},
            {0: 30},
        ],
        monkeypatch
    )

    for component in attached_scheduler.schedulers:
        component.select_elevator = Mock(
            side_effect=AssertionError(
                "Component selection must not be called"
            )
        )

    attached_scheduler.cost(
        elevators[0],
        passenger
    )

    for component in attached_scheduler.schedulers:
        component.select_elevator.assert_not_called()


def test_cost_propagates_component_exception(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Exceptions raised by component cost functions
    must propagate to the caller.
    """
    monkeypatch.setattr(
        attached_scheduler.schedulers[0],
        "cost",
        Mock(side_effect=RuntimeError("Cost failed"))
    )

    with pytest.raises(
        RuntimeError,
        match="Cost failed"
    ):
        attached_scheduler.cost(
            elevators[0],
            passenger
        )


# ========================================================
# Elevator selection
# ========================================================

def test_select_minimum_weighted_cost(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that the elevator with the smallest
    weighted total cost is selected.

    Weights:
        1.0, 0.5, 2.0

    Elevator 0:
        10 + 0.5*20 + 2*3 = 26

    Elevator 1:
        5 + 0.5*10 + 2*2 = 14

    Elevator 2:
        15 + 0.5*5 + 2*4 = 25.5

    Expected: Elevator 1
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 10, 1: 5, 2: 15},
            {0: 20, 1: 10, 2: 5},
            {0: 3, 1: 2, 2: 4},
        ],
        monkeypatch
    )

    selected = attached_scheduler.select_elevator(
        passenger
    )

    assert selected is elevators[1]


def test_select_only_eligible_elevators(
    attached_scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that ineligible elevators cannot be
    selected even when their cost is lower.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[1],
        elevators[2],
    ]

    configure_component_costs(
        attached_scheduler,
        [
            {0: 0, 1: 10, 2: 5},
            {0: 0, 1: 10, 2: 5},
            {0: 0, 1: 10, 2: 5},
        ],
        monkeypatch
    )

    assert attached_scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_tie_selects_first_eligible(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Equal weighted costs must be resolved using
    the order returned by System.eligible_elevators().
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 10, 1: 10, 2: 10},
            {0: 5, 1: 5, 2: 5},
            {0: 2, 1: 2, 2: 2},
        ],
        monkeypatch
    )

    assert attached_scheduler.select_elevator(
        passenger
    ) is elevators[0]


def test_tie_uses_eligible_order(
    attached_scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Tie-breaking must respect the order returned
    by System rather than elevator IDs.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    configure_component_costs(
        attached_scheduler,
        [
            {0: 10, 1: 10, 2: 10},
            {0: 5, 1: 5, 2: 5},
            {0: 2, 1: 2, 2: 2},
        ],
        monkeypatch
    )

    assert attached_scheduler.select_elevator(
        passenger
    ) is elevators[2]


def test_no_eligible_elevators(
    attached_scheduler,
    mock_system,
    passenger
):
    """
    The inherited selection method must raise
    ValueError when no elevators are eligible.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        attached_scheduler.select_elevator(passenger)


# ========================================================
# Changing weights
# ========================================================

def test_set_weights_updates_configuration(scheduler):
    """
    Verify that set_weights() replaces the
    existing weight configuration.
    """
    scheduler.set_weights([2.0, 3.0, 4.0])

    assert scheduler.weights == [2.0, 3.0, 4.0]


def test_set_weights_preserves_component_instances(scheduler):
    """
    Changing weights must not reconstruct
    component schedulers.
    """
    original_components = list(scheduler.schedulers)

    scheduler.set_weights([3.0, 2.0, 1.0])

    for before, after in zip(
        original_components,
        scheduler.schedulers
    ):
        assert before is after


def test_set_weights_rejects_wrong_length(scheduler):
    """
    The number of weights must equal the number
    of component schedulers.
    """
    with pytest.raises(
        ValueError,
        match="Number of weights must match"
    ):
        scheduler.set_weights([1.0, 2.0])


def test_invalid_weight_update_is_atomic(scheduler):
    """
    A failed weight update must leave the previous
    valid configuration unchanged.
    """
    original_weights = scheduler.weights.copy()

    with pytest.raises(ValueError):
        scheduler.set_weights([1.0, -2.0, 3.0])

    assert scheduler.weights == original_weights


def test_changing_weights_changes_selection(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that changing weights can change which
    elevator is selected.

    Elevator 0:
        Wait cost = 1
        Travel cost = 20

    Elevator 1:
        Wait cost = 10
        Travel cost = 1

    With waiting-time weight only:
        Elevator 0 wins.

    With travel-time weight only:
        Elevator 1 wins.
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 1, 1: 10, 2: 100},
            {0: 20, 1: 1, 2: 100},
            {0: 0, 1: 0, 2: 0},
        ],
        monkeypatch
    )

    attached_scheduler.set_weights(
        [1.0, 0.0, 0.0]
    )

    assert attached_scheduler.select_elevator(
        passenger
    ) is elevators[0]

    attached_scheduler.set_weights(
        [0.0, 1.0, 0.0]
    )

    assert attached_scheduler.select_elevator(
        passenger
    ) is elevators[1]


# ========================================================
# Reset behavior
# ========================================================

def test_reset_calls_all_component_resets(
    attached_scheduler,
    monkeypatch
):
    """
    Verify that reset() propagates to every
    component scheduler exactly once.
    """
    mocks = []

    for component in attached_scheduler.schedulers:
        mock_reset = Mock()

        monkeypatch.setattr(
            component,
            "reset",
            mock_reset
        )

        mocks.append(mock_reset)

    attached_scheduler.reset()

    for mock_reset in mocks:
        mock_reset.assert_called_once_with()


def test_reset_preserves_weights(attached_scheduler):
    """
    Reset must preserve configured weights.
    """
    original_weights = attached_scheduler.weights.copy()

    attached_scheduler.reset()

    assert attached_scheduler.weights == original_weights


def test_reset_preserves_system(
    attached_scheduler,
    mock_system
):
    """
    Reset must preserve the System reference
    for the weighted scheduler and all components.
    """
    attached_scheduler.reset()

    assert attached_scheduler.system is mock_system

    for component in attached_scheduler.schedulers:
        assert component.system is mock_system


def test_reset_is_idempotent(attached_scheduler):
    """
    Repeated resets must leave the weighted
    scheduler in the same configuration.
    """
    original_components = list(attached_scheduler.schedulers)
    original_weights = attached_scheduler.weights.copy()

    attached_scheduler.reset()
    attached_scheduler.reset()
    attached_scheduler.reset()

    assert all(a is b for a, b in zip(attached_scheduler.schedulers, original_components))
    assert attached_scheduler.weights == original_weights


def test_reset_preserves_component_instances(
    attached_scheduler
):
    """
    Reset must not reconstruct component schedulers.
    """
    original_components = list(
        attached_scheduler.schedulers
    )

    attached_scheduler.reset()

    for before, after in zip(
        original_components,
        attached_scheduler.schedulers
    ):
        assert before is after


# ========================================================
# State preservation
# ========================================================

def test_selection_does_not_register_passenger(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that selecting an elevator does not
    register the incoming passenger.

    Passenger registration remains System's responsibility.
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 1, 1: 2, 2: 3},
            {0: 1, 1: 2, 2: 3},
            {0: 1, 1: 2, 2: 3},
        ],
        monkeypatch
    )

    attached_scheduler.select_elevator(passenger)

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_selection_does_not_modify_elevator_state(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that selection does not modify
    elevator position or direction.
    """
    for i, elevator in enumerate(elevators):
        elevator.current_floor = i * 10
        elevator.direction = 0

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    configure_component_costs(
        attached_scheduler,
        [
            {0: 1, 1: 2, 2: 3},
            {0: 1, 1: 2, 2: 3},
            {0: 1, 1: 2, 2: 3},
        ],
        monkeypatch
    )

    attached_scheduler.select_elevator(passenger)

    assert [
        (e.current_floor, e.direction)
        for e in elevators
    ] == original_states


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    attached_scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Repeated selection must produce the same
    result when costs and eligibility are unchanged.
    """
    configure_component_costs(
        attached_scheduler,
        [
            {0: 10, 1: 5, 2: 20},
            {0: 10, 1: 5, 2: 20},
            {0: 10, 1: 5, 2: 20},
        ],
        monkeypatch
    )

    first = attached_scheduler.select_elevator(passenger)
    second = attached_scheduler.select_elevator(passenger)
    third = attached_scheduler.select_elevator(passenger)

    assert first is second is third
    assert first is elevators[1]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Separate weighted schedulers can use different
    weight configurations while sharing the same System.
    """
    scheduler1 = WeightedCostBasedScheduler(
        make_components(),
        [1.0, 0.0, 0.0]
    )

    scheduler2 = WeightedCostBasedScheduler(
        make_components(),
        [0.0, 1.0, 0.0]
    )

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    costs = [
        {0: 1, 1: 10, 2: 100},
        {0: 20, 1: 1, 2: 100},
        {0: 0, 1: 0, 2: 0},
    ]

    configure_component_costs(
        scheduler1,
        costs,
        monkeypatch
    )

    configure_component_costs(
        scheduler2,
        costs,
        monkeypatch
    )

    assert scheduler1.select_elevator(
        passenger
    ) is elevators[0]

    assert scheduler2.select_elevator(
        passenger
    ) is elevators[1]
