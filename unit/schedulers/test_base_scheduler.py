
from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def mock_system():
    """
    Create a mocked System containing three elevators.

    BaseScheduler is attached to a System instance rather than
    an elevator collection.

    A mock is sufficient because the base scheduler only
    stores the System reference.

    Concrete subclasses may access:
      - system.elevators
      - system.eligible_elevators(passenger)
      - system.can_serve(passenger)
    """

    system = Mock()

    # Create three mocked elevators with unique IDs.
    elevators = []

    for i in range(3):
        elevator = Mock()
        elevator.id = i
        elevators.append(elevator)

    # Store the elevator collection on System.
    system.elevators = elevators

    # By default, all elevators are eligible.
    system.eligible_elevators.return_value = elevators

    return system


# ========================================================
# Abstract class validation
# ========================================================

def test_cannot_instantiate_base_scheduler(mock_system):
    """
    Verify that BaseScheduler cannot be instantiated directly.

    BaseScheduler defines select_elevator() as an abstract
    method. Python should therefore prevent construction
    until a subclass provides an implementation.
    """

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        BaseScheduler()


def test_incomplete_subclass(mock_system):
    """
    Verify that a subclass which does not implement
    select_elevator() remains abstract.

    Inheriting from BaseScheduler alone is insufficient
    to make the subclass instantiable.
    """

    class IncompleteScheduler(BaseScheduler):
        pass

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        IncompleteScheduler()


# ========================================================
# Base class initialization
# ========================================================

def test_scheduler_initialization(mock_system):
    """
    Verify that set_system() stores the System reference.

    A minimal concrete subclass is defined because
    BaseScheduler cannot be instantiated directly.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    # Verify that the original System reference is stored.
    assert scheduler.system is mock_system

    # Verify that the scheduler can access the elevators
    # managed by System.
    assert len(scheduler.system.elevators) == 3

    assert (
        scheduler.system.elevators[0]
        is mock_system.elevators[0]
    )

    assert (
        scheduler.system.elevators[1]
        is mock_system.elevators[1]
    )


def test_scheduler_empty_elevator_collection():
    """
    Verify that BaseScheduler can be attached to
    a System whose elevator collection is empty.

    The base class does not validate elevator counts.

    In the actual simulator, System.__init__() rejects
    an empty elevator collection.

    This test documents BaseScheduler's behavior
    independently of System validation.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return None

    system = Mock()
    system.elevators = []

    scheduler = ConcreteScheduler()
    scheduler.set_system(system)

    assert scheduler.system is system
    assert len(scheduler.system.elevators) == 0


# ========================================================
# Abstract method implementation
# ========================================================

def test_concrete_subclass_can_be_instantiated(mock_system):
    """
    Verify that a subclass implementing select_elevator()
    can be instantiated successfully.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    assert isinstance(scheduler, BaseScheduler)

    # Verify that the subclass retains System.
    assert scheduler.system is mock_system


def test_select_elevator_interface(mock_system):
    """
    Verify that a concrete subclass can implement the
    select_elevator() interface.

    The subclass retrieves eligible elevators through
    System rather than accessing an elevator collection
    stored directly on the scheduler.

    The test also verifies that selection does not
    register passengers with the elevator.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):

            # Retrieve elevators capable of serving
            # the passenger without a transfer.
            eligible = self.system.eligible_elevators(
                passenger
            )

            # Select the first eligible elevator.
            return eligible[0]

    passenger = Mock()

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    selected = scheduler.select_elevator(passenger)

    # Verify that System was asked for eligible elevators.
    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )

    # Verify that the correct elevator was selected.
    assert selected is mock_system.elevators[0]

    # Selection must not register the passenger.
    selected.add_waiting_passenger.assert_not_called()


# ========================================================
# Inheritance behavior
# ========================================================

def test_subclass_inherits_system_reference(mock_system):
    """
    Verify that subclasses inherit access to System
    through self.system.

    This allows different scheduling algorithms
    to inspect the same elevator collection.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[-1]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    selected = scheduler.select_elevator(Mock())

    assert selected is mock_system.elevators[2]


def test_scheduler_retains_system_reference(mock_system):
    """
    Verify that BaseScheduler stores the original
    System reference rather than copying it.

    Changes to System's elevator collection should
    therefore be visible through the scheduler.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    # Verify that the scheduler references the
    # original System instance.
    assert scheduler.system is mock_system

    # Add another elevator after scheduler construction.
    new_elevator = Mock()
    new_elevator.id = 3

    mock_system.elevators.append(new_elevator)

    # The scheduler should see the updated collection.
    assert len(scheduler.system.elevators) == 4

    assert scheduler.system.elevators[3] is new_elevator


# ========================================================
# System eligibility access
# ========================================================

def test_scheduler_can_access_eligible_elevators(mock_system):
    """
    Verify that a concrete scheduler can retrieve
    eligible elevators through System.

    This is important for zoned and express elevators,
    where not every elevator can serve every passenger.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):

            eligible = self.system.eligible_elevators(
                passenger
            )

            return eligible[0]

    passenger = Mock()

    # Only the second elevator is eligible.
    mock_system.eligible_elevators.return_value = [
        mock_system.elevators[1]
    ]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    selected = scheduler.select_elevator(passenger)

    assert selected is mock_system.elevators[1]

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )


def test_scheduler_can_access_can_serve(mock_system):
    """
    Verify that subclasses can call System.can_serve()
    to determine whether a passenger's journey is
    supported without requiring a transfer.

    BaseScheduler does not perform this validation
    itself. The concrete subclass decides how to use it.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):

            if not self.system.can_serve(passenger):
                return None

            return self.system.elevators[0]

    passenger = Mock()

    mock_system.can_serve.return_value = False

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    selected = scheduler.select_elevator(passenger)

    assert selected is None

    mock_system.can_serve.assert_called_once_with(
        passenger
    )


# ========================================================
# Abstract method contract
# ========================================================

def test_abstract_method_registration():
    """
    Verify that Python recognizes select_elevator()
    as an abstract method.

    This ensures that subclasses are required to
    provide an implementation before instantiation.
    """

    assert (
        "select_elevator"
        in BaseScheduler.__abstractmethods__
    )


def test_implemented_method_is_not_abstract():
    """
    Verify that a concrete subclass implementing
    select_elevator() has no remaining abstract methods.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return None

    assert not ConcreteScheduler.__abstractmethods__


# ========================================================
# Scheduler reset
# ========================================================

def test_base_scheduler_reset_is_not_abstract():
    """
    Verify that reset() is a concrete method.

    Subclasses must implement select_elevator(), but
    they are not required to override reset().

    This allows stateless schedulers to inherit the
    default no-op implementation.
    """

    assert "reset" not in BaseScheduler.__abstractmethods__

    assert "select_elevator" in BaseScheduler.__abstractmethods__


def test_concrete_scheduler_inherits_reset(mock_system):
    """
    Verify that a concrete scheduler can inherit reset()
    without implementing its own version.

    Only select_elevator() must be implemented.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    assert isinstance(scheduler, BaseScheduler)

    # Verify that reset() comes directly from BaseScheduler.
    assert scheduler.reset.__func__ is BaseScheduler.reset

    # Calling reset must not raise an exception.
    scheduler.reset()


def test_default_reset_preserves_system_reference(mock_system):
    """
    Verify that the default reset() implementation does
    not replace or modify the System reference.

    The base implementation is intentionally a no-op.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    original_system = scheduler.system
    original_elevators = scheduler.system.elevators

    scheduler.reset()

    assert scheduler.system is original_system
    assert scheduler.system.elevators is original_elevators


def test_default_reset_preserves_scheduler_state(mock_system):
    """
    Verify that the default reset() implementation does
    not modify arbitrary scheduler attributes.

    This is important for stateless schedulers that
    maintain configuration parameters but no
    simulation-specific assignment history.
    """

    class ConcreteScheduler(BaseScheduler):

        def __init__(self):
            super().__init__()

            self.parameter = 2.5

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.reset()

    assert scheduler.__dict__ == original_state
    assert scheduler.parameter == 2.5


def test_default_reset_is_idempotent(mock_system):
    """
    Verify that calling the default reset() multiple
    times has the same effect as calling it once.

    The scheduler must remain usable after reset.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.system is mock_system

    passenger = Mock()

    selected = scheduler.select_elevator(passenger)

    assert selected is mock_system.elevators[0]


def test_default_reset_does_not_modify_elevators(mock_system):
    """
    Verify that BaseScheduler.reset() does not reset
    or otherwise modify elevator objects.

    Elevator reset is handled separately by System.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    scheduler.reset()

    for elevator in mock_system.elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


def test_subclass_can_override_reset(mock_system):
    """
    Verify that a stateful scheduler can override reset()
    to restore its own simulation-specific state.

    The overridden method should preserve the System
    reference while resetting assignment history.
    """

    class StatefulScheduler(BaseScheduler):

        def __init__(self):
            super().__init__()

            self.assignment_count = 0

        def select_elevator(self, passenger):
            self.assignment_count += 1

            return self.system.elevators[0]

        def reset(self):
            self.assignment_count = 0

    scheduler = StatefulScheduler()
    scheduler.set_system(mock_system)

    passenger = Mock()

    scheduler.select_elevator(passenger)
    scheduler.select_elevator(passenger)

    assert scheduler.assignment_count == 2

    scheduler.reset()

    assert scheduler.assignment_count == 0
    assert scheduler.system is mock_system


def test_reset_return_value(mock_system):
    """
    Verify that the default reset() method returns None.

    Reset is a state-management operation and does not
    produce a result.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.elevators[0]

    scheduler = ConcreteScheduler()
    scheduler.set_system(mock_system)

    result = scheduler.reset()

    assert result is None


# ========================================================
# Deferred System attachment
# ========================================================

@pytest.fixture
def unattached_scheduler():
    """
    Construct a concrete scheduler without attaching System.

    This fixture exercises the deferred-attachment lifecycle
    introduced by BaseScheduler.set_system().
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.system.eligible_elevators(passenger)[0]

    return ConcreteScheduler()


def test_constructor_starts_unattached(unattached_scheduler):
    """
    Verify that a newly constructed scheduler has
    no System reference.
    """

    assert unattached_scheduler.system is None


def test_set_system_attaches_reference(
    unattached_scheduler,
    mock_system
):
    """
    Verify that set_system() retains the exact System
    object supplied by the caller.
    """

    unattached_scheduler.set_system(mock_system)

    assert unattached_scheduler.system is mock_system


def test_set_system_rejects_none(unattached_scheduler):
    """
    Verify that None is not a valid System attachment.

    A failed attachment must leave the scheduler unattached.
    """

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        unattached_scheduler.set_system(None)

    assert unattached_scheduler.system is None


def test_set_system_rejects_different_system(
    unattached_scheduler,
    mock_system
):
    """
    Verify that an attached scheduler cannot be reused
    with a different System instance.

    The original System reference must be preserved.
    """

    unattached_scheduler.set_system(mock_system)

    other = Mock()

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        unattached_scheduler.set_system(other)

    assert unattached_scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(
    unattached_scheduler,
    mock_system
):
    """
    Verify that attaching the same System repeatedly
    does not modify scheduler state.

    This is important for stateful schedulers that
    maintain assignment history.
    """

    unattached_scheduler.set_system(mock_system)

    unattached_scheduler.counter = 7

    unattached_scheduler.set_system(mock_system)

    assert unattached_scheduler.system is mock_system
    assert unattached_scheduler.counter == 7


def test_selection_after_deferred_attachment(
    unattached_scheduler,
    mock_system
):
    """
    Verify that a scheduler constructed without System
    can select elevators after set_system() is called.
    """

    unattached_scheduler.set_system(mock_system)

    passenger = Mock()

    selected = unattached_scheduler.select_elevator(passenger)

    assert selected is mock_system.elevators[0]

    mock_system.eligible_elevators.assert_called_once_with(
        passenger
    )
