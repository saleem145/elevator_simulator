from unittest.mock import Mock

import pytest

from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.cost_based_scheduler import CostBasedScheduler
from src.schedulers.estimated_travel_time_scheduler import (
    EstimatedTravelTimeScheduler,
)


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevators():
    """
    Create three mocked elevators.

    Each elevator has independent waiting and travelling
    passenger collections.

    The scheduler only requires:
      - Elevator direction constants.
      - PassengerCollection.floors().
      - PassengerCollection.get(floor).

    Elevator movement and boarding are not required.
    """
    result = []

    for i in range(3):
        elevator = Mock()

        elevator.id = i
        elevator.IDLE = 0
        elevator.UP = 1
        elevator.DOWN = -1

        elevator.waiting_up = Mock()
        elevator.waiting_down = Mock()
        elevator.travelling_up = Mock()
        elevator.travelling_down = Mock()

        for collection in (
            elevator.waiting_up,
            elevator.waiting_down,
            elevator.travelling_up,
            elevator.travelling_down,
        ):
            collection.floors.return_value = []

        result.append(elevator)

    return result


@pytest.fixture
def mock_system(elevators):
    """
    Create a mocked System.

    All elevators are initially eligible.
    """
    system = Mock()
    system.elevators = elevators
    system.eligible_elevators.return_value = elevators

    return system


@pytest.fixture
def scheduler(mock_system):
    """
    Construct the scheduler without System and attach it.

    This follows the new BaseScheduler lifecycle.
    """
    scheduler = EstimatedTravelTimeScheduler()
    scheduler.set_system(mock_system)

    return scheduler


@pytest.fixture
def passenger_up():
    """
    Passenger travelling upward from floor 5 to floor 20.
    """
    return Mock(
        source=5,
        destination=20,
        direction=1,
    )


@pytest.fixture
def passenger_down():
    """
    Passenger travelling downward from floor 20 to floor 5.
    """
    return Mock(
        source=20,
        destination=5,
        direction=-1,
    )


# ========================================================
# Helper functions
# ========================================================

def configure_collection(collection, passengers_by_floor):
    """
    Configure a mocked PassengerCollection.

    Args:
        collection:
            Mocked collection.

        passengers_by_floor:
            Dictionary mapping floors to passenger lists.

    floors() returns the sorted floor numbers.
    get(floor) returns passengers at that floor.
    """
    collection.floors.return_value = sorted(
        passengers_by_floor
    )

    collection.get.side_effect = (
        lambda floor: passengers_by_floor.get(floor, [])
    )


def make_passenger(destination):
    """
    Create a minimal passenger with a destination floor.
    """
    return Mock(destination=destination)


# ========================================================
# Initialization and inheritance
# ========================================================

def test_initialization(scheduler, mock_system):
    """
    Verify scheduler inheritance and System attachment.
    """
    assert isinstance(scheduler, EstimatedTravelTimeScheduler)
    assert isinstance(scheduler, CostBasedScheduler)
    assert isinstance(scheduler, BaseScheduler)

    assert scheduler.system is mock_system
    assert len(scheduler.system.elevators) == 3


def test_inherits_select_elevator(scheduler):
    """
    Verify that selection is inherited from
    CostBasedScheduler.
    """
    assert (
        scheduler.select_elevator.__func__
        is CostBasedScheduler.select_elevator
    )


def test_implements_cost(scheduler):
    """
    Verify that the concrete scheduler implements cost().
    """
    assert (
        scheduler.cost.__func__
        is EstimatedTravelTimeScheduler.cost
    )


def test_initialization_empty_system():
    """
    A scheduler can attach to a mocked empty System.

    The real System constructor rejects empty elevator
    collections, but BaseScheduler does not validate them.
    """
    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedTravelTimeScheduler()
    scheduler.set_system(system)

    assert scheduler.system is system


# ========================================================
# Deferred System attachment
# ========================================================

def test_constructor_starts_without_system():
    """
    Scheduler construction requires no System argument.
    """
    scheduler = EstimatedTravelTimeScheduler()

    assert scheduler.system is None


def test_set_system_attaches_reference(mock_system):
    """
    set_system() retains the exact System object.
    """
    scheduler = EstimatedTravelTimeScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.system is mock_system


def test_set_system_rejects_none():
    """
    None is not a valid System attachment.
    """
    scheduler = EstimatedTravelTimeScheduler()

    with pytest.raises(
        ValueError,
        match="System cannot be None"
    ):
        scheduler.set_system(None)

    assert scheduler.system is None


def test_set_system_rejects_different_system(mock_system):
    """
    A scheduler cannot be attached to two different Systems.
    """
    scheduler = EstimatedTravelTimeScheduler()
    scheduler.set_system(mock_system)

    with pytest.raises(
        ValueError,
        match="already attached to another System"
    ):
        scheduler.set_system(Mock())

    assert scheduler.system is mock_system


def test_set_system_same_system_is_idempotent(mock_system):
    """
    Reattaching the same System preserves scheduler state.
    """
    scheduler = EstimatedTravelTimeScheduler()
    scheduler.set_system(mock_system)

    original_state = scheduler.__dict__.copy()

    scheduler.set_system(mock_system)

    assert scheduler.__dict__ == original_state


def test_selection_after_deferred_attachment(
    mock_system,
    elevators,
    passenger_up
):
    """
    Selection works after the System has been attached.
    """
    scheduler = EstimatedTravelTimeScheduler()

    scheduler.set_system(mock_system)

    assert scheduler.select_elevator(
        passenger_up
    ) is elevators[0]


# ========================================================
# Intermediate stops: Empty collections
# ========================================================

@pytest.mark.parametrize(
    "direction",
    ["up", "down"]
)
def test_estimate_stops_no_passengers(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction
):
    """
    An elevator with no existing commitments
    has zero intermediate stops in either direction.
    """
    passenger = (
        passenger_up
        if direction == "up"
        else passenger_down
    )

    assert scheduler.estimate_stops(
        elevators[0],
        passenger
    ) == 0


# ========================================================
# Intermediate stops: Onboard passengers
# ========================================================

@pytest.mark.parametrize(
    "direction,stops",
    [
        ("up", [8, 12, 17]),
        ("down", [18, 12, 8]),
    ]
)
def test_onboard_destinations(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction,
    stops
):
    """
    Count distinct onboard destinations strictly
    between the new passenger's source and destination.
    """
    elevator = elevators[0]

    collection = (
        elevator.travelling_up
        if direction == "up"
        else elevator.travelling_down
    )

    configure_collection(
        collection,
        {floor: [] for floor in stops}
    )

    passenger = (
        passenger_up
        if direction == "up"
        else passenger_down
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger
    ) == 3


def test_onboard_destinations_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    Floors at or outside journey endpoints are excluded.

    Journey: 5 -> 20
    Destinations: 2, 5, 10, 20, 25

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
            25: [],
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 1


@pytest.mark.parametrize(
    "direction",
    ["up", "down"]
)
def test_opposite_direction_onboard_ignored(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction
):
    """
    Onboard passengers travelling in the opposite
    direction must not contribute intermediate stops.
    """
    elevator = elevators[0]

    if direction == "up":
        opposite = elevator.travelling_down
        passenger = passenger_up
    else:
        opposite = elevator.travelling_up
        passenger = passenger_down

    configure_collection(
        opposite,
        {
            8: [],
            12: [],
            17: [],
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger
    ) == 0

    opposite.floors.assert_not_called()


# ========================================================
# Intermediate stops: Waiting passengers
# ========================================================

@pytest.mark.parametrize(
    "direction,pickups,destination",
    [
        ("up", [8, 12, 15], 25),
        ("down", [18, 14, 10], 0),
    ]
)
def test_waiting_pickup_floors(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction,
    pickups,
    destination
):
    """
    Waiting passenger pickup floors inside the journey
    contribute intermediate stops.

    Destinations outside the journey are not counted.
    """
    elevator = elevators[0]

    collection = (
        elevator.waiting_up
        if direction == "up"
        else elevator.waiting_down
    )

    configure_collection(
        collection,
        {
            floor: [make_passenger(destination)]
            for floor in pickups
        }
    )

    passenger = (
        passenger_up
        if direction == "up"
        else passenger_down
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger
    ) == len(pickups)


@pytest.mark.parametrize(
    "direction,passengers",
    [
        ("up", {8: [12], 10: [18]}),
        ("down", {18: [12], 15: [8]}),
    ]
)
def test_waiting_passenger_destinations(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction,
    passengers
):
    """
    Count both pickup floors and intermediate
    destinations of waiting passengers.

    Each configuration contains four distinct stops.
    """
    elevator = elevators[0]

    collection = (
        elevator.waiting_up
        if direction == "up"
        else elevator.waiting_down
    )

    configure_collection(
        collection,
        {
            floor: [
                make_passenger(destination)
                for destination in destinations
            ]
            for floor, destinations in passengers.items()
        }
    )

    passenger = (
        passenger_up
        if direction == "up"
        else passenger_down
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger
    ) == 4


def test_waiting_pickups_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    Waiting passengers whose pickup floors are outside
    the journey interval must be ignored entirely.

    Journey: 5 -> 20

    Only pickup 10 and destination 18 contribute.
    """
    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            2: [make_passenger(12)],
            5: [make_passenger(15)],
            10: [make_passenger(18)],
            20: [make_passenger(25)],
            25: [make_passenger(30)],
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 2

    elevator.waiting_up.get.assert_called_once_with(10)


def test_waiting_destinations_outside_journey(
    scheduler,
    elevators,
    passenger_up
):
    """
    An intermediate pickup contributes one stop
    even when its destination lies outside the journey.
    """
    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            10: [make_passenger(25)],
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger_up
    ) == 1


@pytest.mark.parametrize(
    "direction",
    ["up", "down"]
)
def test_opposite_direction_waiting_ignored(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction
):
    """
    Waiting passengers travelling in the opposite
    direction do not contribute intermediate stops.
    """
    elevator = elevators[0]

    if direction == "up":
        opposite = elevator.waiting_down
        passenger = passenger_up
    else:
        opposite = elevator.waiting_up
        passenger = passenger_down

    configure_collection(
        opposite,
        {
            10: [make_passenger(15)],
        }
    )

    assert scheduler.estimate_stops(
        elevator,
        passenger
    ) == 0

    opposite.floors.assert_not_called()


# ========================================================
# Duplicate intermediate stops
# ========================================================

def test_duplicate_stops_counted_once(
    scheduler,
    elevators,
    passenger_up
):
    """
    Multiple commitments to the same floor count
    as one intermediate stop.

    Onboard destination: 12
    Waiting passengers: 8 -> 12, 8 -> 12

    Expected stops: {8, 12}
    """
    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            12: [],
        }
    )

    configure_collection(
        elevator.waiting_up,
        {
            8: [
                make_passenger(12),
                make_passenger(12),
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
    A floor used for both pickup and dropoff
    contributes only one intermediate stop.

    Expected stops: {10, 15}
    """
    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            10: [],
        }
    )

    configure_collection(
        elevator.waiting_up,
        {
            10: [make_passenger(15)],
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
    Multiple passengers at one pickup floor
    contribute one pickup stop and distinct
    intermediate destination stops.

    Expected: {8, 12, 15, 18}
    """
    elevator = elevators[0]

    configure_collection(
        elevator.waiting_up,
        {
            8: [
                make_passenger(12),
                make_passenger(15),
                make_passenger(18),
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

@pytest.mark.parametrize(
    "direction",
    ["up", "down"]
)
def test_estimate_travel_time_no_stops(
    scheduler,
    elevators,
    passenger_up,
    passenger_down,
    direction
):
    """
    Without intermediate stops, estimated travel time
    equals absolute floor distance.

    Both journeys cover 15 floors.
    """
    passenger = (
        passenger_up
        if direction == "up"
        else passenger_down
    )

    assert scheduler.estimate_travel_time(
        elevators[0],
        passenger
    ) == 15


def test_estimate_travel_time_with_stops(
    scheduler,
    elevators,
    passenger_up
):
    """
    Each intermediate stop adds one simulation step.

    Distance: 15
    Stops: 3
    Expected time: 18
    """
    elevator = elevators[0]

    configure_collection(
        elevator.travelling_up,
        {
            8: [],
            12: [],
            15: [],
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
    Downward travel uses absolute distance
    and counts intermediate stops.

    Distance: 15
    Stops: 2
    Expected time: 17
    """
    elevator = elevators[0]

    configure_collection(
        elevator.travelling_down,
        {
            18: [],
            12: [],
        }
    )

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
    Verify delegation to estimate_stops().

    This separates stop estimation from the
    travel-time calculation.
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
    assert calls == [(elevator, passenger_up)]


# ========================================================
# Cost function
# ========================================================

def test_cost_equals_estimated_travel_time(
    scheduler,
    elevators,
    passenger_up
):
    """
    The scheduler's cost is its estimated travel time.
    """
    assert scheduler.cost(
        elevators[0],
        passenger_up
    ) == 15


def test_cost_delegates_to_estimate_travel_time(
    scheduler,
    elevators,
    passenger_up,
    monkeypatch
):
    """
    Verify that cost() delegates to estimate_travel_time()
    with the original elevator and passenger.
    """
    calls = []

    def fake_estimate(elevator, passenger):
        calls.append((elevator, passenger))
        return 23

    monkeypatch.setattr(
        scheduler,
        "estimate_travel_time",
        fake_estimate
    )

    result = scheduler.cost(
        elevators[0],
        passenger_up
    )

    assert result == 23
    assert calls == [(elevators[0], passenger_up)]


# ========================================================
# Elevator selection
# ========================================================

def test_select_first_elevator_on_tie(
    scheduler,
    elevators,
    passenger_up
):
    """
    When all costs are equal, select the first
    eligible elevator.
    """
    assert scheduler.select_elevator(
        passenger_up
    ) is elevators[0]


def test_select_elevator_with_fewest_stops(
    scheduler,
    elevators,
    passenger_up
):
    """
    Select the elevator with the shortest travel time.

    E0: Three intermediate stops.
    E1: One intermediate stop.
    E2: Two intermediate stops.

    Expected: E1.
    """
    configure_collection(
        elevators[0].travelling_up,
        {
            8: [],
            12: [],
            15: [],
        }
    )

    configure_collection(
        elevators[1].travelling_up,
        {
            10: [],
        }
    )

    configure_collection(
        elevators[2].travelling_up,
        {
            8: [],
            15: [],
        }
    )

    assert scheduler.select_elevator(
        passenger_up
    ) is elevators[1]


def test_select_only_eligible_elevator(
    scheduler,
    mock_system,
    elevators,
    passenger_up
):
    """
    Select the only eligible elevator, regardless
    of the costs of ineligible elevators.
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
    Only eligible elevators should have their
    estimated travel time evaluated.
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
    Tie-breaking follows System.eligible_elevators()
    ordering rather than elevator ID.
    """
    mock_system.eligible_elevators.return_value = [
        elevators[2],
        elevators[0],
        elevators[1],
    ]

    assert scheduler.select_elevator(
        passenger_up
    ) is elevators[2]


def test_no_eligible_elevators(
    scheduler,
    mock_system,
    passenger_up
):
    """
    Selection raises ValueError when no eligible
    elevators are available.
    """
    mock_system.eligible_elevators.return_value = []

    with pytest.raises(
        ValueError,
        match="No eligible elevators available"
    ):
        scheduler.select_elevator(passenger_up)


def test_empty_system_selection():
    """
    An empty mocked System cannot select an elevator.
    """
    system = Mock()
    system.elevators = []
    system.eligible_elevators.return_value = []

    scheduler = EstimatedTravelTimeScheduler()
    scheduler.set_system(system)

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
    Selecting an elevator must not register the passenger.

    Registration remains System's responsibility.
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
    Selection must not change elevator position,
    direction, or passenger queues.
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
    Repeated selections produce identical results
    when elevator state and eligibility are unchanged.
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
    Separate scheduler instances can share a System
    while remaining independent objects.
    """
    scheduler1 = EstimatedTravelTimeScheduler()
    scheduler2 = EstimatedTravelTimeScheduler()

    scheduler1.set_system(mock_system)
    scheduler2.set_system(mock_system)

    assert scheduler1 is not scheduler2
    assert scheduler1.system is mock_system
    assert scheduler2.system is mock_system

    assert scheduler1.select_elevator(
        passenger_up
    ) is elevators[0]

    assert scheduler2.select_elevator(
        passenger_up
    ) is elevators[0]


# ========================================================
# Passenger argument forwarding
# ========================================================

def test_eligibility_checked_for_every_request(
    scheduler,
    mock_system
):
    """
    Eligibility must be checked separately for
    each incoming passenger request.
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
    The scheduler returns the original Elevator object,
    not an ID or a copy.
    """
    assert scheduler.select_elevator(
        passenger_up
    ) is elevators[0]


def test_scheduler_retains_system_reference(
    scheduler,
    mock_system
):
    """
    The scheduler retains the exact attached System.
    """
    assert scheduler.system is mock_system


# ========================================================
# Reset behavior
# ========================================================

def test_reset_inherited_from_base_scheduler(scheduler):
    """
    The stateless scheduler inherits BaseScheduler.reset().
    """
    assert (
        scheduler.reset.__func__
        is BaseScheduler.reset
    )


def test_reset_preserves_attachment(
    scheduler,
    mock_system
):
    """
    Reset must not replace or detach System.
    """
    scheduler.reset()

    assert scheduler.system is mock_system


def test_reset_is_idempotent(scheduler):
    """
    Repeated resets must preserve scheduler state.
    """
    original_state = scheduler.__dict__.copy()

    scheduler.reset()
    scheduler.reset()
    scheduler.reset()

    assert scheduler.__dict__ == original_state
