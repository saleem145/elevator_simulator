from unittest.mock import Mock, call

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler


# ========================================================
# Concrete scheduler for testing
# ========================================================

class ExampleCostScheduler(CostBasedScheduler):
    """
    Concrete implementation of CostBasedScheduler
    used exclusively for unit testing.

    The cost of assigning a passenger to an elevator
    is retrieved from a dictionary indexed by elevator ID.

    This allows tests to control costs independently
    of elevator position, direction, capacity, and
    passenger queues.

    Example:

        costs = {
            0: 10,
            1: 5,
            2: 20
        }

    Elevator 1 should be selected because its cost
    is the smallest.
    """

    def __init__(self, system, costs):
        """
        Initialize the test scheduler.

        Args:
            system:
                Mocked System instance.

            costs:
                Dictionary mapping elevator IDs to
                numerical assignment costs.
        """
        super().__init__(system)

        self.costs = costs

    def cost(self, elevator, passenger):
        """
        Return the configured cost for an elevator.

        The passenger argument is retained to match
        the CostBasedScheduler interface.
        """
        return self.costs[elevator.id]


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    Real Elevator objects are unnecessary because
    CostBasedScheduler does not inspect elevator
    movement, occupancy, or passenger queues.

    It delegates cost evaluation to subclasses.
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

    By default, all elevators are eligible for
    every passenger request.

    Tests can override eligible_elevators() to
    simulate zoned and express elevator configurations.
    """
    system = Mock()

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def passenger():
    """
    Create a mocked passenger request.

    CostBasedScheduler does not inspect passenger
    attributes directly.

    The passenger is forwarded to:
      - System.eligible_elevators()
      - The concrete cost() implementation.
    """
    return Mock()


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh concrete cost-based scheduler.

    Initial costs:

        Elevator 0: 10
        Elevator 1: 5
        Elevator 2: 20

    Elevator 1 has the lowest cost.
    """
    return ExampleCostScheduler(
        mock_system,
        {
            0: 10,
            1: 5,
            2: 20,
        }
    )


# ========================================================
# Abstract class validation
# ========================================================

def test_cannot_instantiate_cost_based_scheduler(mock_system):
    """
    Verify that CostBasedScheduler cannot be
    instantiated directly.

    The cost() method is abstract and must be
    implemented by a concrete subclass.
    """
    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        CostBasedScheduler(mock_system)


def test_cost_method_is_abstract():
    """
    Verify that Python recognizes cost() as
    an abstract method.

    CostBasedScheduler must require subclasses
    to provide a cost implementation.
    """
    assert (
        "cost"
        in CostBasedScheduler.__abstractmethods__
    )


def test_select_elevator_is_not_abstract():
    """
    Verify that CostBasedScheduler provides a
    concrete select_elevator() implementation.

    Subclasses should not need to duplicate
    the elevator-selection algorithm.
    """
    assert (
        "select_elevator"
        not in CostBasedScheduler.__abstractmethods__
    )


def test_incomplete_subclass_cannot_be_instantiated(mock_system):
    """
    Verify that inheriting from CostBasedScheduler
    without implementing cost() leaves the
    subclass abstract.
    """

    class IncompleteScheduler(CostBasedScheduler):
        pass

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        IncompleteScheduler(mock_system)


def test_concrete_subclass_can_be_instantiated(mock_system):
    """
    Verify that implementing cost() satisfies
    the abstract scheduler interface.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 1, 1: 2, 2: 3}
    )

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system


# ========================================================
# Inheritance and initialization
# ========================================================

def test_inheritance():
    """
    Verify that CostBasedScheduler inherits
    from BaseScheduler.
    """
    assert issubclass(
        CostBasedScheduler,
        BaseScheduler
    )


def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler retains the
    original System reference and cost configuration.
    """
    assert scheduler.system is mock_system

    assert scheduler.costs == {
        0: 10,
        1: 5,
        2: 20,
    }


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler stores the original
    System instance rather than copying it.
    """
    assert scheduler.system is mock_system


def test_scheduler_uses_current_system_elevators(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that eligibility is retrieved from System
    for each selection.

    CostBasedScheduler must not cache the elevator
    collection during initialization.
    """
    assert scheduler.select_elevator(passenger) is elevators[1]

    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


# ========================================================
# Basic minimum-cost selection
# ========================================================

def test_select_minimum_cost(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the elevator with the lowest
    numerical cost is selected.

    Costs:
        Elevator 0: 10
        Elevator 1: 5
        Elevator 2: 20

    Expected:
        Elevator 1
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_first_elevator_when_cheapest(
    mock_system,
    elevators,
    passenger
):
    """
    Verify selection when the first elevator
    has the minimum cost.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 1, 1: 10, 2: 20}
    )

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_select_last_elevator_when_cheapest(
    mock_system,
    elevators,
    passenger
):
    """
    Verify selection when the last elevator
    has the minimum cost.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 20, 1: 10, 2: 1}
    )

    assert scheduler.select_elevator(passenger) is elevators[2]


@pytest.mark.parametrize(
    "costs,expected_id",
    [
        ({0: 1, 1: 2, 2: 3}, 0),
        ({0: 3, 1: 1, 2: 2}, 1),
        ({0: 3, 1: 2, 2: 1}, 2),
        ({0: 0, 1: 5, 2: 10}, 0),
        ({0: 10, 1: 0, 2: 5}, 1),
        ({0: 10, 1: 5, 2: 0}, 2),
        ({0: -5, 1: 0, 2: 10}, 0),
        ({0: 1.5, 1: 0.5, 2: 2.5}, 1),
        ({0: 1000, 1: 2000, 2: 500}, 2),
    ]
)
def test_selection_with_different_costs(
    mock_system,
    elevators,
    passenger,
    costs,
    expected_id
):
    """
    Verify minimum-cost selection for:
      - Positive integer costs.
      - Zero costs.
      - Negative costs.
      - Floating-point costs.
      - Large costs.

    CostBasedScheduler imposes no restrictions
    on the numeric range returned by cost().
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        costs
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[expected_id]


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
    Verify that the only eligible elevator is selected
    regardless of the costs of other elevators.

    This is important for zoned and express elevators.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_ineligible_elevator_not_selected(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Verify that ineligible elevators cannot be selected.

    Elevator 1 has the lowest cost but is ineligible.

    Eligible elevators:
        Elevator 0: Cost 10
        Elevator 2: Cost 20

    Elevator 0 must be selected.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_ineligible_elevator_cost_not_evaluated(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() is called only for eligible
    elevators.

    Ineligible elevators must not influence selection.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    evaluated = []

    def cost(elevator, request):
        evaluated.append(elevator.id)
        return elevator.id

    monkeypatch.setattr(
        scheduler,
        "cost",
        cost
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]

    assert evaluated == [0, 2]


def test_eligibility_changes_between_requests(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that eligibility is retrieved separately
    for each passenger request.

    Different passengers may have different eligible
    elevators depending on their source and destination.
    """
    passengers = [
        Mock(id="P1"),
        Mock(id="P2"),
        Mock(id="P3"),
    ]

    mock_system.eligible_elevators.side_effect = [
        [elevators[0]],
        [elevators[2]],
        [elevators[1]],
    ]

    selected = [
        scheduler.select_elevator(p)
        for p in passengers
    ]

    assert selected == [
        elevators[0],
        elevators[2],
        elevators[1],
    ]

    assert mock_system.eligible_elevators.call_count == 3


# ========================================================
# Tie-breaking
# ========================================================

def test_tie_selects_first_eligible(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that when multiple elevators have
    identical minimum costs, the first eligible
    elevator is selected.

    Python's min() preserves the first minimum.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 5, 1: 5, 2: 10}
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[0]


def test_all_costs_equal(
    mock_system,
    elevators,
    passenger
):
    """
    Verify deterministic selection when every
    elevator has the same cost.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 10, 1: 10, 2: 10}
    )

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_tie_uses_eligible_list_order(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that tie-breaking uses the order returned
    by System.eligible_elevators().

    The scheduler must not reorder the eligible list.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[1],
        elevators[0],
    ]

    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 5, 1: 5, 2: 5}
    )

    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[2]


def test_partial_tie(
    mock_system,
    elevators,
    passenger
):
    """
    Verify tie-breaking when only two elevators
    share the minimum cost.
    """
    scheduler = ExampleCostScheduler(
        mock_system,
        {0: 10, 1: 5, 2: 5}
    )

    assert scheduler.select_elevator(passenger) is elevators[1]


# ========================================================
# Cost function invocation
# ========================================================

def test_cost_called_once_per_eligible_elevator(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() is evaluated exactly once
    for every eligible elevator.

    The scheduler must not evaluate an elevator
    more than once during a selection.
    """
    mock_cost = Mock(
        side_effect=lambda e, p: e.id
    )

    monkeypatch.setattr(
        scheduler,
        "cost",
        mock_cost
    )

    scheduler.select_elevator(passenger)

    assert mock_cost.call_count == 3

    assert mock_cost.call_args_list == [
        call(elevators[0], passenger),
        call(elevators[1], passenger),
        call(elevators[2], passenger),
    ]


def test_cost_receives_original_passenger(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() receives the original
    passenger object without copying or modifying it.
    """
    received = []

    def cost(elevator, request):
        received.append(request)
        return elevator.id

    monkeypatch.setattr(
        scheduler,
        "cost",
        cost
    )

    scheduler.select_elevator(passenger)

    assert len(received) == 3

    assert all(
        request is passenger
        for request in received
    )


def test_cost_receives_original_elevator(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that cost() receives the actual Elevator
    objects returned by System.

    The scheduler must not construct copies.
    """
    received = []

    def cost(elevator, request):
        received.append(elevator)
        return elevator.id

    monkeypatch.setattr(
        scheduler,
        "cost",
        cost
    )

    scheduler.select_elevator(passenger)

    assert received == elevators

    for actual, expected in zip(received, elevators):
        assert actual is expected


def test_cost_evaluation_order(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Verify that costs are evaluated in the order
    returned by System.eligible_elevators().
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    evaluated = []

    def cost(elevator, request):
        evaluated.append(elevator.id)
        return elevator.id

    monkeypatch.setattr(
        scheduler,
        "cost",
        cost
    )

    scheduler.select_elevator(passenger)

    assert evaluated == [2, 0, 1]


# ========================================================
# Error handling
# ========================================================

def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the scheduler raises ValueError
    when no elevators are eligible.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_empty_system():
    """
    Verify that selection fails when the mocked
    System contains no elevators.

    The real System constructor normally rejects
    empty elevator collections.
    """
    system = Mock()

    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = ExampleCostScheduler(system, {})

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())


def test_no_cost_evaluation_when_no_eligible(
    scheduler,
    mock_system,
    passenger,
    monkeypatch
):
    """
    Verify that cost() is not called when no
    eligible elevators are available.

    The eligibility check must occur before
    cost evaluation.
    """
    mock_system.eligible_elevators.return_value = []

    mock_cost = Mock()

    monkeypatch.setattr(
        scheduler,
        "cost",
        mock_cost
    )

    with pytest.raises(ValueError):
        scheduler.select_elevator(passenger)

    mock_cost.assert_not_called()


def test_cost_exception_propagates(
    scheduler,
    passenger,
    monkeypatch
):
    """
    Verify that exceptions raised by cost()
    propagate to the caller.

    CostBasedScheduler does not suppress
    cost evaluation errors.
    """
    mock_cost = Mock(
        side_effect=RuntimeError("Cost calculation failed")
    )

    monkeypatch.setattr(
        scheduler,
        "cost",
        mock_cost
    )

    with pytest.raises(
        RuntimeError,
        match="Cost calculation failed"
    ):
        scheduler.select_elevator(passenger)


def test_missing_cost_raises_key_error(
    scheduler,
    passenger
):
    """
    Verify that errors from the concrete cost
    implementation propagate.

    The test scheduler uses a dictionary, so
    a missing elevator cost raises KeyError.
    """
    scheduler.costs = {
        0: 10,
    }

    with pytest.raises(KeyError):
        scheduler.select_elevator(passenger)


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

    System remains responsible for adding the
    passenger to the selected elevator's waiting queue.
    """
    scheduler.select_elevator(passenger)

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

    Cost evaluation is performed by the concrete
    scheduler implementation.
    """
    scheduler.select_elevator(passenger)

    for elevator in elevators:
        assert elevator.mock_calls == []


def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that the selected elevator is the original
    object returned by System rather than a copy or ID.
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that repeated selections produce the
    same result when costs and eligibility are unchanged.

    CostBasedScheduler maintains no assignment history.
    """
    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    third = scheduler.select_elevator(passenger)

    assert first is second is third

    assert first is elevators[1]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger
):
    """
    Verify that separate scheduler instances can
    maintain independent cost configurations.
    """
    scheduler1 = ExampleCostScheduler(
        mock_system,
        {0: 1, 1: 10, 2: 20}
    )

    scheduler2 = ExampleCostScheduler(
        mock_system,
        {0: 20, 1: 10, 2: 1}
    )

    assert scheduler1 is not scheduler2

    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system

    assert scheduler1.select_elevator(passenger) is elevators[0]
    assert scheduler2.select_elevator(passenger) is elevators[2]


def test_cost_changes_between_requests(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that cost() is evaluated for each request
    using the current cost configuration.

    Costs must not be cached between selections.
    """
    assert scheduler.select_elevator(passenger) is elevators[1]

    scheduler.costs = {
        0: 1,
        1: 10,
        2: 20,
    }

    assert scheduler.select_elevator(passenger) is elevators[0]


# ========================================================
# Passenger forwarding
# ========================================================

def test_passenger_forwarded_to_eligibility(
    scheduler,
    mock_system,
    passenger
):
    """
    Verify that the original passenger object is
    forwarded to System.eligible_elevators().
    """
    scheduler.select_elevator(passenger)

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_none_passenger(
    scheduler,
    mock_system,
    elevators
):
    """
    Verify that CostBasedScheduler does not directly
    validate passenger objects.

    The mocked System accepts None and returns
    eligible elevators.

    Passenger validation belongs to System.
    """
    selected = scheduler.select_elevator(None)

    assert selected is elevators[1]

    mock_system.eligible_elevators.assert_called_once_with(
        None
    )


# ========================================================
# Reset behavior
# ========================================================

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    Verify that CostBasedScheduler inherits the
    default reset() method from BaseScheduler.

    Cost-based selection itself is stateless.
    """
    assert (
        scheduler.reset.__func__
        is BaseScheduler.reset
    )


def test_reset_preserves_configuration(
    scheduler,
    mock_system
):
    """
    Verify that resetting the scheduler preserves:
      - The System reference.
      - The configured cost dictionary.

    The default reset implementation is a no-op.
    """
    original_system = scheduler.system
    original_costs = scheduler.costs

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system is mock_system

    assert scheduler.costs is original_costs


def test_reset_is_idempotent(scheduler):
    """
    Verify that repeated reset calls leave the
    scheduler in the same state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state


def test_reset_reproduces_selection_sequence(
    scheduler,
    elevators,
    passenger
):
    """
    Verify that reset() does not alter deterministic
    minimum-cost selection.

    Repeated selections with unchanged costs and
    eligibility should produce identical results.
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

    assert first_run == second_run

    assert all(
        elevator is elevators[1]
        for elevator in first_run
    )


def test_reset_does_not_modify_elevators(
    scheduler,
    elevators
):
    """
    Verify that scheduler.reset() does not modify
    elevator state.

    Elevator reset is handled by System.reset().
    """
    scheduler.reset()

    for elevator in elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()
