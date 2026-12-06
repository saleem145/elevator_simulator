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

    Costs are retrieved from a dictionary indexed
    by elevator ID.

    The scheduler is constructed independently of System.

    System is attached later using set_system().
    """

    def __init__(self, costs):
        """
        Initialize the test scheduler.

        Args:
            costs:
                Dictionary mapping elevator IDs
                to numerical assignment costs.
        """
        super().__init__()

        self.costs = costs

    def cost(self, elevator, passenger):
        """
        Return the configured cost for an elevator.

        The passenger argument is retained to satisfy
        the CostBasedScheduler interface.
        """
        return self.costs[elevator.id]


# ========================================================
# Helper functions
# ========================================================

def create_scheduler(system, costs):
    """
    Construct and attach an ExampleCostScheduler.

    Args:
        system:
            System instance to attach.

        costs:
            Dictionary mapping elevator IDs to costs.

    Returns:
        Initialized ExampleCostScheduler.
    """
    scheduler = ExampleCostScheduler(costs)
    scheduler.set_system(system)

    return scheduler


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators with unique IDs.

    CostBasedScheduler delegates cost evaluation
    to subclasses, so real Elevator objects are
    unnecessary.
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

    All elevators are eligible by default.
    """
    system = Mock()

    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def passenger():
    """
    Create a mocked incoming passenger request.

    CostBasedScheduler forwards the passenger to:
      - System.eligible_elevators()
      - The concrete cost() implementation.
    """
    return Mock()


@pytest.fixture
def scheduler(mock_system):
    """
    Create a concrete scheduler with costs:

        Elevator 0: 10
        Elevator 1: 5
        Elevator 2: 20

    Elevator 1 should be selected.
    """
    return create_scheduler(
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

def test_cannot_instantiate_cost_based_scheduler():
    """
    CostBasedScheduler cannot be instantiated directly
    because cost() is abstract.
    """
    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        CostBasedScheduler()


def test_cost_method_is_abstract():
    """
    Verify that cost() is registered as an abstract method.
    """
    assert (
        "cost"
        in CostBasedScheduler.__abstractmethods__
    )


def test_select_elevator_is_not_abstract():
    """
    CostBasedScheduler implements select_elevator().

    Concrete subclasses only need to implement cost().
    """
    assert (
        "select_elevator"
        not in CostBasedScheduler.__abstractmethods__
    )


def test_incomplete_subclass_cannot_be_instantiated():
    """
    A subclass that does not implement cost()
    remains abstract.
    """

    class IncompleteScheduler(CostBasedScheduler):
        pass

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        IncompleteScheduler()


def test_concrete_subclass_can_be_instantiated(mock_system):
    """
    Implementing cost() satisfies the abstract interface.
    """
    scheduler = ExampleCostScheduler({
        0: 1,
        1: 2,
        2: 3,
    })

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)
    assert scheduler.system is mock_system


# ========================================================
# Inheritance and initialization
# ========================================================

def test_inheritance():
    """
    Verify that CostBasedScheduler inherits BaseScheduler.
    """
    assert issubclass(
        CostBasedScheduler,
        BaseScheduler
    )


def test_initialization(scheduler, mock_system):
    """
    Verify System attachment and cost configuration.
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
    The scheduler stores the original System reference.
    """
    assert scheduler.system is mock_system


def test_scheduler_uses_current_system_elevators(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    Eligibility is retrieved from System for each request.

    The scheduler must not cache the eligible collection.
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
    Select the elevator with the lowest numerical cost.

    Costs:
        E0 = 10
        E1 = 5
        E2 = 20

    Expected: E1.
    """
    selected = scheduler.select_elevator(passenger)

    assert selected is elevators[1]


def test_select_first_elevator_when_cheapest(
    mock_system,
    elevators,
    passenger
):
    """
    Verify selection when the first elevator is cheapest.
    """
    scheduler = create_scheduler(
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
    Verify selection when the last elevator is cheapest.
    """
    scheduler = create_scheduler(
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
      - Positive integers.
      - Zero.
      - Negative values.
      - Floating-point values.
      - Large values.

    CostBasedScheduler does not constrain cost ranges.
    """
    scheduler = create_scheduler(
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
    The only eligible elevator must be selected,
    regardless of other elevator costs.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_ineligible_elevator_not_selected(
    scheduler,
    mock_system,
    elevators,
    passenger
):
    """
    An ineligible elevator cannot be selected,
    even when it has the lowest cost.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[0],
        elevators[2]
    ]

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_ineligible_elevator_cost_not_evaluated(
    scheduler,
    mock_system,
    elevators,
    passenger,
    monkeypatch
):
    """
    Cost is evaluated only for eligible elevators.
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
    Eligibility is retrieved independently for each request.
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
    When multiple elevators share the minimum cost,
    select the first eligible elevator.
    """
    scheduler = create_scheduler(
        mock_system,
        {0: 5, 1: 5, 2: 10}
    )

    assert scheduler.select_elevator(passenger) is elevators[0]


def test_all_costs_equal(
    mock_system,
    elevators,
    passenger
):
    """
    All equal costs select the first eligible elevator.
    """
    scheduler = create_scheduler(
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
    Tie-breaking follows System.eligible_elevators()
    order rather than elevator ID.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[1],
        elevators[0],
    ]

    scheduler = create_scheduler(
        mock_system,
        {0: 5, 1: 5, 2: 5}
    )

    assert scheduler.select_elevator(passenger) is elevators[2]


def test_partial_tie(
    mock_system,
    elevators,
    passenger
):
    """
    Verify tie-breaking when only two elevators
    share the minimum cost.
    """
    scheduler = create_scheduler(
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
    Cost is evaluated exactly once per eligible elevator
    in the order returned by System.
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
    passenger,
    monkeypatch
):
    """
    Every cost evaluation receives the original
    passenger object, not a copy.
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
    assert all(request is passenger for request in received)


def test_cost_receives_original_elevator(
    scheduler,
    elevators,
    passenger,
    monkeypatch
):
    """
    Cost receives the original elevator objects
    returned by System.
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
    Cost evaluation follows eligible elevator order.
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
    No eligible elevators must raise ValueError.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger)


def test_empty_system():
    """
    An empty mocked System cannot select an elevator.
    """
    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = create_scheduler(system, {})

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
    Cost must not be evaluated when eligibility is empty.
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
    Exceptions raised by cost() must propagate.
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
    Errors raised by concrete cost implementations
    must propagate through CostBasedScheduler.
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
    Scheduler selection must not register passengers.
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
    CostBasedScheduler does not invoke elevator methods
    or change elevator state.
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
    Selection returns the original elevator object.
    """
    assert scheduler.select_elevator(passenger) is elevators[1]


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger
):
    """
    Repeated selections with unchanged costs and eligibility
    must produce identical results.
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
    Separate schedulers may share a System while
    maintaining independent cost configurations.
    """
    scheduler1 = create_scheduler(
        mock_system,
        {0: 1, 1: 10, 2: 20}
    )

    scheduler2 = create_scheduler(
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
    Updated costs must affect subsequent selections.

    CostBasedScheduler does not cache costs.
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
    Verify the original passenger is forwarded to System.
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
    CostBasedScheduler delegates passenger validation
    to System and does not inspect the passenger directly.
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
    The stateless CostBasedScheduler inherits
    BaseScheduler.reset().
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
    Reset preserves System and configured costs.
    """
    original_system = scheduler.system
    original_costs = scheduler.costs

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system is mock_system
    assert scheduler.costs is original_costs


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets do not change scheduler state.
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
    Identical costs and eligibility must produce
    the same selection sequence after reset.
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
    Scheduler reset must not modify elevator objects.
    """
    scheduler.reset()

    for elevator in elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_unattached():
    """
    A newly constructed scheduler has no System reference.
    """
    scheduler = ExampleCostScheduler({0: 1})

    assert scheduler.system is None
    assert scheduler.costs == {0: 1}


def test_set_system_attaches_original_reference(mock_system):
    """
    set_system() stores the original System instance.
    """
    scheduler = ExampleCostScheduler({0: 1})

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    None cannot be attached as System.
    """
    scheduler = ExampleCostScheduler({0: 1})

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    A scheduler already attached to one System cannot
    be attached to a different System.
    """
    scheduler = ExampleCostScheduler({0: 1})

    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_preserves_configuration(
    mock_system
):
    """
    Reattaching the same System must not change
    the scheduler's cost configuration.
    """
    costs = {0: 1, 1: 2, 2: 3}

    scheduler = ExampleCostScheduler(costs)
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state
    assert scheduler.costs is costs


def test_selection_after_deferred_attachment(
    mock_system,
    elevators,
    passenger
):
    """
    A scheduler constructed independently of System
    can select elevators after attachment.
    """
    scheduler = ExampleCostScheduler({
        0: 20,
        1: 5,
        2: 10,
    })

    assert scheduler.system is None

    scheduler.set_system(mock_system)

    assert scheduler.select_elevator(passenger) is elevators[1]
