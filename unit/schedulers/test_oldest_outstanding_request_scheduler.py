"""Tests for OldestOutstandingRequestScheduler.

The scheduler chooses the eligible elevator whose newest *active* request
is oldest. Completed passengers are absent from the four active queues.
"""

from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.oldest_outstanding_request_scheduler import (
    OldestOutstandingRequestScheduler,
)


COLLECTIONS = (
    "waiting_up",
    "waiting_down",
    "travelling_up",
    "travelling_down",
)


def make_collection():
    """Minimal read-only stand-in for PassengerCollection.floors/get."""
    items = {}
    collection = Mock()
    collection.floors.side_effect = lambda: list(items)
    collection.get.side_effect = lambda floor: tuple(items.get(floor, ()))
    collection.items_by_floor = items
    return collection


def make_elevator(elevator_id):
    elevator = Mock(id=elevator_id)
    for name in COLLECTIONS:
        setattr(elevator, name, make_collection())
    return elevator


def add_request(elevator, collection_name, floor, request_time):
    passenger = Mock(request_time=request_time)
    collection = getattr(elevator, collection_name)
    collection.items_by_floor.setdefault(floor, []).append(passenger)
    return passenger


@pytest.fixture
def elevators():
    return [make_elevator(i) for i in range(3)]


@pytest.fixture
def mock_system(elevators):
    system = Mock()
    system.elevators = elevators
    system.current_time = 100
    system.eligible_elevators.return_value = elevators
    return system


@pytest.fixture
def scheduler(mock_system):
    instance = OldestOutstandingRequestScheduler()
    instance.set_system(mock_system)
    return instance


@pytest.fixture
def passenger():
    return Mock(id="NEW", request_time=100)


# --------------------------------------------------------
# Construction and inheritance
# --------------------------------------------------------

def test_construction_starts_unattached():
    scheduler = OldestOutstandingRequestScheduler()
    assert scheduler.system is None
    assert isinstance(scheduler, BaseScheduler)
    assert isinstance(scheduler, CostBasedScheduler)


def test_inherits_minimum_cost_selection(scheduler):
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )
    assert scheduler.cost.__func__ is OldestOutstandingRequestScheduler.cost


def test_system_attachment(scheduler, mock_system):
    assert scheduler.system is mock_system


def test_rejects_none_system():
    scheduler = OldestOutstandingRequestScheduler()
    with pytest.raises(ValueError, match="System cannot be None"):
        scheduler.set_system(None)
    assert scheduler.system is None


def test_rejects_second_system(scheduler, mock_system):
    with pytest.raises(ValueError, match="already attached"):
        scheduler.set_system(Mock())
    assert scheduler.system is mock_system


def test_same_system_attachment_is_idempotent(scheduler, mock_system):
    scheduler.set_system(mock_system)
    assert scheduler.system is mock_system


# --------------------------------------------------------
# Latest active request time
# --------------------------------------------------------

def test_latest_request_empty_elevator(scheduler, elevators):
    assert scheduler.latest_request_time(elevators[0]) is None


@pytest.mark.parametrize("collection_name", COLLECTIONS)
def test_latest_request_each_collection(scheduler, elevators, collection_name):
    elevator = elevators[0]
    add_request(elevator, collection_name, 7, 12)
    add_request(elevator, collection_name, 7, 35)
    add_request(elevator, collection_name, 9, 21)
    assert scheduler.latest_request_time(elevator) == 35


def test_latest_request_across_all_four_collections(scheduler, elevators):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 10)
    add_request(elevator, "waiting_down", 12, 45)
    add_request(elevator, "travelling_up", 20, 32)
    add_request(elevator, "travelling_down", 4, 70)
    assert scheduler.latest_request_time(elevator) == 70


def test_latest_request_does_not_use_oldest_active_request(scheduler, elevators):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 5)
    add_request(elevator, "travelling_down", 4, 90)
    assert scheduler.latest_request_time(elevator) == 90


def test_latest_request_with_zero_timestamp(scheduler, elevators):
    add_request(elevators[0], "waiting_up", 1, 0)
    assert scheduler.latest_request_time(elevators[0]) == 0


def test_latest_request_with_equal_timestamps(scheduler, elevators):
    add_request(elevators[0], "waiting_up", 1, 50)
    add_request(elevators[0], "waiting_down", 10, 50)
    assert scheduler.latest_request_time(elevators[0]) == 50


def test_latest_request_ignores_removed_completed_passengers(scheduler, elevators):
    elevator = elevators[0]
    add_request(elevator, "travelling_up", 12, 90)
    add_request(elevator, "waiting_down", 7, 30)
    assert scheduler.latest_request_time(elevator) == 90
    elevator.travelling_up.items_by_floor.clear()
    assert scheduler.latest_request_time(elevator) == 30


# --------------------------------------------------------
# Cost calculation
# --------------------------------------------------------

def test_empty_elevator_cost_is_negative_infinity(scheduler, elevators, passenger):
    assert scheduler.cost(elevators[0], passenger) == float("-inf")


@pytest.mark.parametrize(
    "latest,current_time,expected",
    [(20, 100, -80), (100, 100, 0), (0, 100, -100), (110, 100, 10)],
)
def test_cost_latest_minus_current_time(
    scheduler, mock_system, elevators, passenger,
    latest, current_time, expected,
):
    mock_system.current_time = current_time
    add_request(elevators[0], "waiting_up", 2, latest)
    assert scheduler.cost(elevators[0], passenger) == expected


def test_cost_uses_newest_not_oldest_request(scheduler, elevators, passenger):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 10)
    add_request(elevator, "travelling_up", 9, 80)
    assert scheduler.cost(elevator, passenger) == -20


def test_cost_does_not_use_incoming_passenger_time(scheduler, elevators):
    add_request(elevators[0], "waiting_up", 2, 25)
    assert scheduler.cost(elevators[0], Mock(request_time=999)) == -75


def test_cost_changes_when_active_passenger_added(scheduler, elevators, passenger):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 20)
    assert scheduler.cost(elevator, passenger) == -80
    add_request(elevator, "waiting_down", 9, 75)
    assert scheduler.cost(elevator, passenger) == -25


def test_cost_changes_when_latest_request_removed(scheduler, elevators, passenger):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 20)
    add_request(elevator, "travelling_down", 9, 75)
    elevator.travelling_down.items_by_floor.clear()
    assert scheduler.cost(elevator, passenger) == -80


# --------------------------------------------------------
# Selection and eligibility
# --------------------------------------------------------

def test_selects_first_empty_elevator(scheduler, elevators, passenger):
    assert scheduler.select_elevator(passenger) is elevators[0]


def test_selects_empty_over_occupied(scheduler, elevators, passenger):
    add_request(elevators[0], "waiting_up", 2, 5)
    add_request(elevators[1], "waiting_down", 7, 10)
    assert scheduler.select_elevator(passenger) is elevators[2]


def test_selects_oldest_newest_request(scheduler, elevators, passenger):
    # E0 newest=80, E1 newest=50, E2 newest=90; choose E1.
    add_request(elevators[0], "waiting_up", 2, 10)
    add_request(elevators[0], "waiting_down", 7, 80)
    add_request(elevators[1], "travelling_up", 9, 50)
    add_request(elevators[2], "travelling_down", 1, 90)
    assert scheduler.select_elevator(passenger) is elevators[1]


def test_selection_uses_only_eligible_elevators(
    scheduler, mock_system, elevators, passenger,
):
    add_request(elevators[0], "waiting_up", 2, 20)
    add_request(elevators[1], "waiting_up", 2, 50)
    add_request(elevators[2], "waiting_up", 2, 90)
    mock_system.eligible_elevators.return_value = [elevators[1], elevators[2]]
    assert scheduler.select_elevator(passenger) is elevators[1]
    mock_system.eligible_elevators.assert_called_once_with(passenger)


def test_tie_uses_eligible_order(scheduler, mock_system, elevators, passenger):
    add_request(elevators[0], "waiting_up", 2, 40)
    add_request(elevators[1], "waiting_down", 7, 40)
    mock_system.eligible_elevators.return_value = [elevators[1], elevators[0]]
    assert scheduler.select_elevator(passenger) is elevators[1]


def test_no_eligible_elevators_raises(scheduler, mock_system, passenger):
    mock_system.eligible_elevators.return_value = []
    with pytest.raises(ValueError, match="No eligible elevators available"):
        scheduler.select_elevator(passenger)


def test_single_eligible_elevator(scheduler, mock_system, elevators, passenger):
    mock_system.eligible_elevators.return_value = [elevators[2]]
    assert scheduler.select_elevator(passenger) is elevators[2]


def test_eligibility_rechecked_for_every_request(scheduler, mock_system):
    mock_system.eligible_elevators.side_effect = [
        [mock_system.elevators[0]],
        [mock_system.elevators[2]],
    ]
    assert scheduler.select_elevator(Mock()) is mock_system.elevators[0]
    assert scheduler.select_elevator(Mock()) is mock_system.elevators[2]
    assert mock_system.eligible_elevators.call_count == 2


def test_selection_does_not_update_assignment_history(scheduler, passenger):
    assert "assignment_count" not in scheduler.__dict__
    assert "last_assigned" not in scheduler.__dict__
    scheduler.select_elevator(passenger)
    assert "assignment_count" not in scheduler.__dict__
    assert "last_assigned" not in scheduler.__dict__


# --------------------------------------------------------
# No mutation and reset
# --------------------------------------------------------

def test_cost_does_not_modify_passenger_collections(scheduler, elevators, passenger):
    elevator = elevators[0]
    add_request(elevator, "waiting_up", 2, 15)
    add_request(elevator, "travelling_down", 8, 45)
    before = {
        name: {
            floor: tuple(passengers)
            for floor, passengers in getattr(elevator, name).items_by_floor.items()
        }
        for name in COLLECTIONS
    }
    scheduler.cost(elevator, passenger)
    after = {
        name: {
            floor: tuple(passengers)
            for floor, passengers in getattr(elevator, name).items_by_floor.items()
        }
        for name in COLLECTIONS
    }
    assert after == before


def test_selection_does_not_register_passenger(scheduler, elevators, passenger):
    scheduler.select_elevator(passenger)
    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_reset_preserves_system(scheduler, mock_system):
    scheduler.reset()
    assert scheduler.system is mock_system


def test_reset_is_noop(scheduler):
    before = scheduler.__dict__.copy()
    scheduler.reset()
    assert scheduler.__dict__ == before


def test_reset_does_not_modify_elevators(scheduler, elevators):
    scheduler.reset()
    for elevator in elevators:
        elevator.reset.assert_not_called()
        elevator.add_waiting_passenger.assert_not_called()


def test_repeated_selection_is_deterministic_without_queue_changes(
    scheduler, elevators, passenger,
):
    add_request(elevators[0], "waiting_up", 2, 50)
    add_request(elevators[1], "waiting_down", 8, 30)
    add_request(elevators[2], "travelling_up", 10, 70)
    first = scheduler.select_elevator(passenger)
    second = scheduler.select_elevator(passenger)
    assert first is second is elevators[1]
