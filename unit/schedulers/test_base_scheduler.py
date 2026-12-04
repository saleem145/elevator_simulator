
from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler


# --------------------------------------------------------
# Abstract class validation
# --------------------------------------------------------

def test_cannot_instantiate_base_scheduler():
    """
    Verify that BaseScheduler cannot be instantiated directly.

    BaseScheduler defines select_elevator() as an abstract
    method. Python should therefore prevent construction
    until a subclass provides an implementation.
    """

    elevators = [Mock(), Mock()]

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        BaseScheduler(elevators)


def test_incomplete_subclass():
    """
    Verify that a subclass which does not implement
    select_elevator() remains abstract.

    Inheriting from BaseScheduler alone is insufficient
    to make the subclass instantiable.
    """

    class IncompleteScheduler(BaseScheduler):
        pass

    elevators = [Mock(), Mock()]

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        IncompleteScheduler(elevators)


# --------------------------------------------------------
# Base class initialization
# --------------------------------------------------------

def test_scheduler_initialization():
    """
    Verify that the BaseScheduler constructor correctly
    stores the elevator collection.

    A minimal concrete subclass is defined because
    BaseScheduler cannot be instantiated directly.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.elevators[0]

    elevators = [Mock(), Mock()]

    scheduler = ConcreteScheduler(elevators)

    # Verify that the original collection is stored.
    assert scheduler.elevators is elevators

    # Verify that the collection contains both elevators.
    assert len(scheduler.elevators) == 2

    assert scheduler.elevators[0] is elevators[0]
    assert scheduler.elevators[1] is elevators[1]


def test_scheduler_empty_elevator_collection():
    """
    Verify that BaseScheduler accepts an empty collection.

    The base class does not validate the number of elevators.
    Validation is handled by the System constructor.

    This test documents the current behavior rather than
    imposing additional validation requirements.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return None

    elevators = []

    scheduler = ConcreteScheduler(elevators)

    assert scheduler.elevators is elevators
    assert len(scheduler.elevators) == 0


# --------------------------------------------------------
# Abstract method implementation
# --------------------------------------------------------

def test_concrete_subclass_can_be_instantiated():
    """
    Verify that a subclass implementing select_elevator()
    can be instantiated successfully.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.elevators[0]

    elevators = [Mock(), Mock()]

    scheduler = ConcreteScheduler(elevators)

    assert isinstance(scheduler, BaseScheduler)


def test_select_elevator_interface():
    """
    Verify that a concrete subclass can implement the
    select_elevator() interface.

    The test uses mocked elevators and a mocked passenger
    because their internal behavior is irrelevant here.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.elevators[0]

    elevators = [Mock(), Mock()]
    passenger = Mock()

    scheduler = ConcreteScheduler(elevators)

    selected = scheduler.select_elevator(passenger)

    # The scheduler should return an elevator object.
    assert selected is elevators[0]

    # Selection should not modify passenger queues.
    elevators[0].add_waiting_passenger.assert_not_called()


# --------------------------------------------------------
# Inheritance behavior
# --------------------------------------------------------

def test_subclass_inherits_elevator_reference():
    """
    Verify that subclasses inherit access to the
    elevator collection through self.elevators.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.elevators[-1]

    elevators = [Mock(), Mock(), Mock()]

    scheduler = ConcreteScheduler(elevators)

    selected = scheduler.select_elevator(Mock())

    assert selected is elevators[2]


def test_scheduler_retains_elevator_reference():
    """
    Verify that BaseScheduler stores a reference to the
    original elevator collection rather than copying it.

    Changes to the original list should therefore be
    visible through the scheduler.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return self.elevators[0]

    elevators = [Mock()]

    scheduler = ConcreteScheduler(elevators)

    # Add another elevator after scheduler construction.
    new_elevator = Mock()
    elevators.append(new_elevator)

    # The scheduler should see the updated collection.
    assert len(scheduler.elevators) == 2
    assert scheduler.elevators[1] is new_elevator


# --------------------------------------------------------
# Abstract method contract
# --------------------------------------------------------

def test_abstract_method_registration():
    """
    Verify that Python recognizes select_elevator()
    as an abstract method.

    This ensures that subclasses are required to
    provide an implementation before instantiation.
    """

    assert "select_elevator" in BaseScheduler.__abstractmethods__


def test_implemented_method_is_not_abstract():
    """
    Verify that a concrete subclass implementing
    select_elevator() has no remaining abstract methods.
    """

    class ConcreteScheduler(BaseScheduler):

        def select_elevator(self, passenger):
            return None

    assert not ConcreteScheduler.__abstractmethods__
