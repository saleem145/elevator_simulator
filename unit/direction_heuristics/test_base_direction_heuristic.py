from unittest.mock import Mock

import pytest

from src.direction_heuristics.base_direction_heuristic import (
    BaseDirectionHeuristic
)


# --------------------------------------------------------
# Abstract class validation
# --------------------------------------------------------

def test_cannot_instantiate_base_direction_heuristic():
    """
    Verify that BaseDirectionHeuristic cannot be
    instantiated directly.

    The class declares compute_direction() as an abstract
    method, so Python should prevent construction until
    a subclass implements it.
    """

    elevator = Mock()

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        BaseDirectionHeuristic(elevator)


def test_incomplete_subclass():
    """
    Verify that a subclass which does not implement
    compute_direction() remains abstract.

    Simply inheriting from BaseDirectionHeuristic is
    insufficient to make a subclass instantiable.
    """

    class IncompleteHeuristic(BaseDirectionHeuristic):
        pass

    elevator = Mock()

    with pytest.raises(
        TypeError,
        match="abstract"
    ):
        IncompleteHeuristic(elevator)


# --------------------------------------------------------
# Base class initialization
# --------------------------------------------------------

def test_heuristic_initialization():
    """
    Verify that the base constructor correctly stores
    the associated elevator object.

    A minimal concrete subclass is used because the
    abstract base class cannot be instantiated directly.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.IDLE

    elevator = Mock()
    elevator.IDLE = 0

    heuristic = ConcreteHeuristic(elevator)

    # Verify that the original elevator reference is stored.
    assert heuristic.elevator is elevator

    # Verify that the subclass can access elevator attributes.
    assert heuristic.compute_direction() == 0


def test_initialization_with_none():
    """
    Verify that the base constructor accepts None
    as the elevator reference.

    BaseDirectionHeuristic does not validate the
    elevator argument during initialization.

    This documents the current implementation behavior.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return 0

    heuristic = ConcreteHeuristic(None)

    assert heuristic.elevator is None


# --------------------------------------------------------
# Abstract method implementation
# --------------------------------------------------------

def test_concrete_subclass_can_be_instantiated():
    """
    Verify that a subclass implementing compute_direction()
    can be instantiated successfully.

    The resulting object should also be an instance
    of BaseDirectionHeuristic.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.UP

    elevator = Mock()
    elevator.UP = 1

    heuristic = ConcreteHeuristic(elevator)

    assert isinstance(heuristic, BaseDirectionHeuristic)

    assert heuristic.compute_direction() == 1


@pytest.mark.parametrize(
    "direction",
    [
        0,   # IDLE
        1,   # UP
        -1,  # DOWN
    ]
)
def test_compute_direction_interface(direction):
    """
    Verify that a concrete heuristic can return each
    supported elevator direction.

    The base class defines the interface but does not
    implement direction-selection logic.

    This test uses a minimal subclass whose result
    is supplied during initialization.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def __init__(self, elevator, direction):
            super().__init__(elevator)
            self.direction = direction

        def compute_direction(self):
            return self.direction

    elevator = Mock()

    heuristic = ConcreteHeuristic(
        elevator,
        direction
    )

    assert heuristic.compute_direction() == direction


# --------------------------------------------------------
# Inheritance behavior
# --------------------------------------------------------

def test_subclass_inherits_elevator_reference():
    """
    Verify that subclasses inherit access to the
    elevator reference stored by the base constructor.

    The subclass should be able to inspect the elevator
    without requiring its own constructor.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.direction

    elevator = Mock()
    elevator.direction = 1

    heuristic = ConcreteHeuristic(elevator)

    assert heuristic.elevator is elevator
    assert heuristic.compute_direction() == 1


def test_heuristic_retains_elevator_reference():
    """
    Verify that the heuristic retains a reference
    to the original elevator rather than copying it.

    Changes to the elevator's state after construction
    should be visible through the heuristic.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.direction

    elevator = Mock()
    elevator.direction = 1

    heuristic = ConcreteHeuristic(elevator)

    # Initially, the elevator is travelling UP.
    assert heuristic.compute_direction() == 1

    # Change the elevator's direction.
    elevator.direction = -1

    # The heuristic should observe the updated state.
    assert heuristic.compute_direction() == -1


def test_independent_heuristic_instances():
    """
    Verify that different heuristic instances can be
    associated with different elevators.

    Each heuristic should retain its own elevator reference.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.direction

    elevator1 = Mock()
    elevator1.direction = 1

    elevator2 = Mock()
    elevator2.direction = -1

    heuristic1 = ConcreteHeuristic(elevator1)
    heuristic2 = ConcreteHeuristic(elevator2)

    assert heuristic1.elevator is elevator1
    assert heuristic2.elevator is elevator2

    assert heuristic1.compute_direction() == 1
    assert heuristic2.compute_direction() == -1


# --------------------------------------------------------
# Abstract method contract
# --------------------------------------------------------

def test_abstract_method_registration():
    """
    Verify that Python recognizes compute_direction()
    as an abstract method.

    The __abstractmethods__ attribute contains the
    names of abstract methods that must be implemented
    by concrete subclasses.
    """

    assert (
        "compute_direction"
        in BaseDirectionHeuristic.__abstractmethods__
    )


def test_implemented_method_is_not_abstract():
    """
    Verify that a subclass implementing compute_direction()
    has no remaining abstract methods.

    This confirms that the subclass satisfies the
    abstract interface contract.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return 0

    assert not ConcreteHeuristic.__abstractmethods__


# --------------------------------------------------------
# Method behavior
# --------------------------------------------------------

def test_compute_direction_does_not_modify_elevator():
    """
    Demonstrate that a concrete heuristic can calculate
    a direction without modifying the elevator.

    The abstract base class does not enforce this behavior,
    but the example subclass follows the intended contract.
    """

    class ConcreteHeuristic(BaseDirectionHeuristic):

        def compute_direction(self):
            return self.elevator.UP

    elevator = Mock()
    elevator.UP = 1
    elevator.direction = 0

    heuristic = ConcreteHeuristic(elevator)

    result = heuristic.compute_direction()

    # Verify that the desired direction is returned.
    assert result == 1

    # Verify that the elevator's actual direction is unchanged.
    assert elevator.direction == 0

    # The heuristic should not invoke movement methods.
    elevator.move_one_floor.assert_not_called()
    elevator.set_direction.assert_not_called()
