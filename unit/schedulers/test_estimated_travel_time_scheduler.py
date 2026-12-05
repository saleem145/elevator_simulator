from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    Each elevator has:
      - A unique ID.
      - Direction constants matching the real Elevator.
      - Separate waiting and travelling passenger collections.

    Mocked collections are sufficient because the scheduler
    only calls:
      - floors()
      - get(floor)

    Actual Elevator movement, boarding, and capacity
    behavior are not needed for these unit tests.
    """

    result = []

    for i in range(3):

        elevator = Mock()

        elevator.id = i

        # Direction constants.
        elevator.IDLE = 0
        elevator.UP = 1
        elevator.DOWN = -1

        # Create independent passenger collections.
        elevator.waiting_up = Mock()
        elevator.waiting_down = Mock()

        elevator.travelling_up = Mock()
        elevator.travelling_down = Mock()

        # By default, all collections are empty.
        elevator.waiting_up.floors.return_value = []
        elevator.waiting_down.floors.return_value = []

        elevator.travelling_up.floors.return_value = []
        elevator.travelling_down.floors.return_value = []

        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System managing three elevators.

    By default, every elevator is eligible.

    Tests can override eligible_elevators() to simulate
    zoned and express elevator configurations.
    """

    system = Mock()

    system.elevators = elevators

    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Create a fresh EstimatedTravelTimeScheduler.

    Each test receives an independent scheduler instance.
    """

    return EstimatedTravelTimeScheduler(mock_system)


@pytest.fixture
def passenger_up():
    """
    Create a passenger travelling upward.

    Source: 5
    Destination: 20
    Direction: UP
    """

    passenger = Mock()

    passenger.source = 5
    passenger.destination = 20
    passenger.direction = 1

    return passenger


@pytest.fixture
def passenger_down():
    """
    Create a passenger travelling downward.

    Source: 20
    Destination: 5
    Direction: DOWN
    """

    passenger = Mock()

    passenger.source = 20
    passenger.destination = 5
    passenger.direction = -1

    return passenger


# ========================================================
# Helper functions
# ========================================================

def configure_collection(collection, passengers_by_floor):
    """
    Configure a mocked PassengerCollection.

    Args:
        collection:
            Mocked passenger collection.

        passengers_by_floor:
            Dictionary mapping floor numbers to lists
            of passenger objects.

    The helper configures:
      - floors() to return the collection's floor numbers.
      - get(floor) to return passengers at that floor.

    This allows tests to construct realistic passenger
    commitments without requiring actual Elevator objects.
    """

    collection.floors.return_value = sorted(
        passengers_by_floor.keys()
    )

    collection.get.side_effect = (
        lambda floor: passengers_by_floor.get(floor, [])
    )


def make_passenger(destination):
    """
    Create a minimal mocked passenger.

    Only destination is needed because estimate_stops()
    reads waiting_passenger.destination.
    """

    passenger = Mock()
    passenger.destination = destination

    return passenger


# ========================================================
# Scheduler initialization
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify that the scheduler:
      - Inherits from BaseScheduler.
      - Retains the original System reference.
      - Can access the elevator collection through System.
    """

    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system

    assert len(scheduler.system.elevators) == 3


def test_initialization_empty_system():
    """
    Verify that the scheduler constructor does not
    independently validate the elevator collection.

    The real System constructor rejects empty elevator
    collections, but BaseScheduler only stores System.
    """

    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedTravelTimeScheduler(system)

    assert scheduler.system is system


# ========================================================
# Intermediate stops: Empty collections
# ========================================================

def test_estimate_stops_no_passengers(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that no intermediate stops are estimated
    when there are no onboard or waiting passengers.
    """

    stops = scheduler.estimate_stops(
        elevators[0],
        passenger_up
    )

    assert stops == 0


def test_estimate_stops_no_passengers_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that a downward journey also produces
    zero stops when passenger collections are empty.

    This exercises the DOWN direction branch.
    """

    stops = scheduler.estimate_stops(
        elevators[0],
        passenger_down
    )

    assert stops == 0


# ========================================================
# Intermediate stops: Onboard passengers
# ========================================================

def test_onboard_destinations_up(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that destinations of existing onboard
    upward-travelling passengers are counted.

    New passenger:
        5 -> 20

    Existing onboard destinations:
        8, 12, 17

    Expected intermediate stops:
        {8, 12, 17}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            8: [],
            12: [],
            17: []
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 3


def test_onboard_destinations_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that downward-travelling onboard destinations
    are counted for a downward passenger journey.

    New passenger:
        20 -> 5

    Existing onboard destinations:
        18, 12, 8

    Expected intermediate stops:
        {18, 12, 8}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_down,
        {
            18: [],
            12: [],
            8: []
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_down
    ) == 3


def test_onboard_destinations_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that destinations outside the passenger's
    source-to-destination interval are ignored.

    New passenger:
        5 -> 20

    Onboard destinations:
        2, 5, 10, 20, 25

    Only floor 10 is strictly intermediate.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            2: [],
            5: [],
            10: [],
            20: [],
            25: []
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 1


def test_opposite_direction_onboard_ignored(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that onboard destinations belonging to
    the opposite direction are ignored.

    The new passenger travels UP, so only travelling_up
    should be inspected.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_down,
        {
            8: [],
            12: [],
            17: []
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 0

    elevator.travelling_down.floors.assert_not_called()


def test_opposite_direction_onboard_ignored_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that travelling_up destinations are ignored
    when the new passenger travels DOWN.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            8: [],
            12: []
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_down
    ) == 0

    elevator.travelling_up.floors.assert_not_called()


# ========================================================
# Intermediate stops: Waiting passengers
# ========================================================

def test_waiting_pickup_floors_up(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that pickup floors of waiting UP passengers
    are counted as intermediate stops.

    New passenger:
        5 -> 20

    Waiting pickup floors:
        8, 12, 15

    Their destinations lie beyond floor 20, so only
    pickup floors contribute stops.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            8: [make_passenger(25)],
            12: [make_passenger(25)],
            15: [make_passenger(25)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 3


def test_waiting_pickup_floors_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that waiting DOWN passenger pickup floors
    are counted during a downward journey.

    New passenger:
        20 -> 5

    Waiting pickups:
        18, 14, 10

    Their destinations lie below floor 5.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_down,
        {
            18: [make_passenger(0)],
            14: [make_passenger(0)],
            10: [make_passenger(0)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_down
    ) == 3


def test_waiting_passenger_destinations_up(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that waiting passenger destinations are
    included when they fall inside the new journey.

    New passenger:
        5 -> 20

    Waiting passengers:
        8 -> 12
        10 -> 18

    Expected stops:
        {8, 10, 12, 18}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            8: [make_passenger(12)],
            10: [make_passenger(18)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 4


def test_waiting_passenger_destinations_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that waiting passenger destinations are
    counted for downward travel.

    New passenger:
        20 -> 5

    Waiting passengers:
        18 -> 12
        15 -> 8

    Expected stops:
        {18, 15, 12, 8}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_down,
        {
            18: [make_passenger(12)],
            15: [make_passenger(8)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_down
    ) == 4


def test_waiting_pickups_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that waiting passengers outside the
    journey interval are ignored entirely.

    New passenger:
        5 -> 20

    Waiting pickups:
        2, 5, 10, 20, 25

    Only pickup floor 10 is intermediate.

    Passengers waiting outside the interval must not
    contribute destination stops either.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            2: [make_passenger(12)],
            5: [make_passenger(15)],
            10: [make_passenger(18)],
            20: [make_passenger(25)],
            25: [make_passenger(30)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 2

    # Only the intermediate pickup floor is inspected.
    elevator.waiting_up.get.assert_called_once_with(10)


def test_waiting_destinations_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that waiting passengers with destinations
    outside the new journey contribute only their
    intermediate pickup floor.

    New passenger:
        5 -> 20

    Waiting passenger:
        10 -> 25

    Expected stop:
        {10}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            10: [make_passenger(25)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 1


def test_opposite_direction_waiting_ignored(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that DOWN waiting passengers do not
    contribute stops during an UP journey.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_down,
        {
            10: [make_passenger(2)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 0

    elevator.waiting_down.floors.assert_not_called()


def test_opposite_direction_waiting_ignored_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that UP waiting passengers do not
    contribute stops during a DOWN journey.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            10: [make_passenger(18)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_down
    ) == 0

    elevator.waiting_up.floors.assert_not_called()


# ========================================================
# Intermediate stops: Duplicate handling
# ========================================================

def test_duplicate_stops_counted_once(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that multiple passengers requiring the
    same stopping floor contribute only one stop.

    Onboard destination:
        12

    Waiting passenger:
        8 -> 12

    Expected stops:
        {8, 12}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            12: []
        }
    )

    configure_collection(
        elevator.waiting_up,
        {
            8: [
                make_passenger(12),
                make_passenger(12)
            ]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 2


def test_pickup_and_dropoff_same_floor(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that a floor used for both pickup and
    dropoff counts as one intermediate stop.

    Onboard passenger destination:
        10

    Waiting passenger pickup:
        10 -> 15

    Expected stops:
        {10, 15}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            10: []
        }
    )

    configure_collection(
        elevator.waiting_up,
        {
            10: [make_passenger(15)]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 2


def test_multiple_waiting_passengers_same_floor(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that multiple waiting passengers at one
    pickup floor contribute one pickup stop, while
    distinct intermediate destinations are counted.

    Waiting passengers:
        8 -> 12
        8 -> 15
        8 -> 18

    Expected stops:
        {8, 12, 15, 18}
    """

    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            8: [
                make_passenger(12),
                make_passenger(15),
                make_passenger(18)
            ]
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 4


# ========================================================
# Travel-time estimation
# ========================================================

def test_estimate_travel_time_no_stops(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that travel time equals floor distance
    when no intermediate stops exist.

    Journey:
        5 -> 20

    Distance:
        15 floors
    """

    assert scheduler.estimate_travel_time(
        elevators[0],
        passenger_up
    ) == 15


def test_estimate_travel_time_with_stops(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that each intermediate stop adds one
    simulation time step.

    Journey:
        5 -> 20

    Intermediate stops:
        {8, 12, 15}

    Estimated travel time:
        15 + 3 = 18
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            8: [],
            12: [],
            15: []
        }
    )

    assert scheduler.estimate_travel_time(
        elevator,
        passenger_up
    ) == 18


def test_estimate_travel_time_down(
    scheduler,
    elevators,
    passenger_down
):
    """
    Verify that downward travel uses absolute distance
    and counts intermediate stops correctly.
    """

    elevator = elevators[0]

    configure_collection(
        elevator.travelling_down,
        {
            18: [],
            12: []
        }
    )

    # Distance = 15, stops = 2.
    assert scheduler.estimate_travel_time(
        elevator,
        passenger_down
    ) == 17


def test_estimate_travel_time_calls_estimate_stops(
    scheduler,
    elevators,
    passenger_up,
    monkeypatch
):
    """
    Verify that estimate_travel_time() delegates
    intermediate-stop calculation to estimate_stops().

    This keeps stop estimation separate from the
    travel-time formula.
    """

    elevator = elevators[0]

    calls = []

    def fake_estimate_stops(e, p):
        calls.append((e, p))
        return 4

    monkeypatch.setattr(
        scheduler,
        "estimate_stops",
        fake_estimate_stops
    )

    result = scheduler.estimate_travel_time(
        elevator,
        passenger_up
    )

    assert result == 19

    assert len(calls) == 1
    assert calls[0][0] is elevator
    assert calls[0][1] is passenger_up


# ========================================================
# Elevator selection
# ========================================================

def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that the first eligible elevator is selected
    when all elevators have equal estimated travel times.

    All elevators have empty passenger collections,
    so their estimated travel times are identical.
    """

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[0]


def test_select_elevator_with_fewest_stops(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that the scheduler selects the elevator
    with the shortest estimated travel time.

    All elevators travel the same floor distance.

    Elevator 0: Three intermediate stops.
    Elevator 1: One intermediate stop.
    Elevator 2: Two intermediate stops.

    Elevator 1 should be selected.
    """

    configure_collection(
        elevators[0].travelling_up,
        {
            8: [],
            12: [],
            15: []
        }
    )

    configure_collection(
        elevators[1].travelling_up,
        {
            10: []
        }
    )

    configure_collection(
        elevators[2].travelling_up,
        {
            8: [],
            15: []
        }
    )

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[1]


def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger_up
):
    """
    Verify that an elevator is selected when it is
    the only eligible elevator, regardless of stops.

    This simulates express or zoned elevator service.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2]
    ]

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[2]

    mock_system.eligible_elevators.assert_called_once_with(
        passenger_up
    )


def test_ineligible_elevator_not_evaluated(
    scheduler,
    mock_system,
    elevators,
    passenger_up,
    monkeypatch
):
    """
    Verify that estimated travel time is calculated
    only for eligible elevators.

    An ineligible elevator must never influence
    the scheduler's selection.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[1]
    ]

    evaluated = []

    def fake_estimate(elevator, passenger):
        evaluated.append(elevator)
        return 10

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        fake_estimate
    )

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[1]

    assert evaluated == [elevators[1]]


def test_eligible_list_order_resolves_ties(
    scheduler,
    mock_system,
    elevators,
    passenger_up
):
    """
    Verify that ties are resolved using the order
    returned by System.eligible_elevators().

    The scheduler does not reorder eligible elevators.
    """

    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1]
    ]

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[2]


def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger_up
):
    """
    Verify that the scheduler raises ValueError when
    no elevator can serve the passenger.

    This covers the explicit error branch.
    """

    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger_up)


def test_empty_system_selection():
    """
    Verify that a mocked System with no elevators
    cannot select an elevator.

    The actual System constructor rejects empty
    elevator collections.
    """

    system = Mock()

    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedTravelTimeScheduler(system)

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(Mock())


# ========================================================
# Scheduler responsibility
# ========================================================

def test_scheduler_does_not_register_passenger(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that the scheduler only selects an elevator.

    System.assign_elevator() remains responsible for
    registering the passenger with the selected elevator.
    """

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[0]

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


def test_scheduler_does_not_modify_elevator_state(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that selecting an elevator does not modify
    elevator position, direction, or passenger collections.

    The scheduler should only inspect existing state.
    """

    for elevator in elevators:
        elevator.current_floor = 10
        elevator.direction = elevator.IDLE

    original_states = [
        (e.current_floor, e.direction)
        for e in elevators
    ]

    scheduler.select_elevator(passenger_up)

    assert [
        (e.current_floor, e.direction)
        for e in elevators
    ] == original_states

    for elevator in elevators:
        elevator.add_waiting_passenger.assert_not_called()


# ========================================================
# Deterministic behavior
# ========================================================

def test_repeated_selection_same_state(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that repeated selections produce the same
    result when elevator state is unchanged.

    This scheduler does not maintain an assignment
    counter or round-robin index.
    """

    first = scheduler.select_elevator(passenger_up)
    second = scheduler.select_elevator(passenger_up)
    third = scheduler.select_elevator(passenger_up)

    assert first is second is third
    assert first is elevators[0]


def test_independent_scheduler_instances(
    mock_system,
    elevators,
    passenger_up
):
    """
    Verify that separate scheduler instances retain
    independent references while producing identical
    results for identical system state.
    """

    scheduler1 = EstimatedTravelTimeScheduler(mock_system)
    scheduler2 = EstimatedTravelTimeScheduler(mock_system)

    assert scheduler1 is not scheduler2

    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system

    assert scheduler1.select_elevator(passenger_up) is elevators[0]
    assert scheduler2.select_elevator(passenger_up) is elevators[0]


# ========================================================
# Passenger argument forwarding
# ========================================================

def test_eligibility_checked_for_every_request(
    scheduler,
    mock_system
):
    """
    Verify that System.eligible_elevators() is called
    separately for each passenger request.

    This is necessary because different journeys
    may have different eligible elevator sets.
    """

    passengers = [
        Mock(source=5, destination=20, direction=1),
        Mock(source=10, destination=2, direction=-1),
        Mock(source=0, destination=15, direction=1),
    ]

    for passenger in passengers:
        scheduler.select_elevator(passenger)

    assert mock_system.eligible_elevators.call_count == 3

    for passenger in passengers:
        mock_system.eligible_elevators.assert_any_call(
            passenger
        )


def test_scheduler_returns_original_elevator(
    scheduler,
    elevators,
    passenger_up
):
    """
    Verify that the scheduler returns the original
    Elevator object rather than an ID or a copy.
    """

    selected = scheduler.select_elevator(passenger_up)

    assert selected is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    Verify that the scheduler retains the original
    System reference inherited from BaseScheduler.
    """

    assert scheduler.system is mock_system
