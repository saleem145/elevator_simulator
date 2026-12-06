from unittest.mock import Mock, patch

import pandas as pd
import pytest

from src.elevator import Elevator
from src.passenger import Passenger
from src.system import System


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def mock_dependencies():
    """
    Create two mocked elevators and a mocked scheduler.

    Elevator 0 starts at floor 0.
    Elevator 1 starts at floor 19.

    Both initially serve floors 0 through 19.

    The scheduler factory is patched so these tests
    exercise System independently of scheduling logic.
    """

    elevators = []

    for i, floor in enumerate((0, 19)):
        elevator = Mock(spec=Elevator)

        elevator.id = i
        elevator.served_floors = frozenset(range(20))
        elevator.current_floor = floor
        elevator.direction = Elevator.IDLE

        elevator.can_serve.side_effect = (
            lambda passenger, e=elevator: (
                passenger.source in e.served_floors
                and passenger.destination in e.served_floors
            )
        )

        elevator.travelling_passenger_count.return_value = 0
        elevator.waiting_passenger_count.return_value = 0
        elevator.has_waiting_passengers.return_value = False
        elevator.has_onboard_passengers.return_value = False

        elevator.update.return_value = {
            "floor": floor,
            "boarded": [],
            "dropped_off": [],
            "moved": False,
        }

        elevators.append(elevator)

    with patch("src.system.get_scheduler") as mock_factory:
        scheduler = Mock()

        mock_factory.return_value = Mock(
            return_value=scheduler
        )

        scheduler.select_elevator.side_effect = (
            lambda passenger: elevators[0]
        )

        yield {
            "elevators": elevators,
            "scheduler": scheduler,
            "get_scheduler": mock_factory,
        }


@pytest.fixture
def system(mock_dependencies):
    """Create a System with two mocked elevators."""

    return System(
        elevators=mock_dependencies["elevators"],
        scheduler="round_robin_scheduler"
    )


@pytest.fixture
def passenger():
    """Create a passenger requesting floor 0 to floor 5."""

    return Passenger(
        passenger_id="P1",
        source=0,
        destination=5,
        request_time=0
    )


# ========================================================
# Constructor tests
# ========================================================

def test_initialization(system, mock_dependencies):
    """Verify initial system configuration and state."""

    assert system.num_elevators == 2
    assert not hasattr(system, "num_floors")
    assert not hasattr(system, "served_floors")

    assert system.elevators == mock_dependencies["elevators"]
    assert system.elevators is not mock_dependencies["elevators"]

    assert system.current_time == 0
    assert system.has_run is False

    mock_dependencies["get_scheduler"].assert_called_once_with(
        "round_robin_scheduler"
    )

    assert system.scheduler is mock_dependencies["scheduler"]


def test_constructor_copies_elevator_list(mock_dependencies):
    """Verify that System makes a shallow list copy."""

    original = mock_dependencies["elevators"]

    system = System(
        elevators=original,
        scheduler="round_robin_scheduler"
    )

    assert system.elevators[0] is original[0]
    assert system.elevators[1] is original[1]

    original.clear()

    assert len(system.elevators) == 2


def test_constructor_accepts_tuple(mock_dependencies):
    """Verify that tuples can be supplied as elevator collections."""

    elevators = tuple(mock_dependencies["elevators"])

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert isinstance(system.elevators, list)
    assert system.elevators == list(elevators)


def test_single_elevator(mock_dependencies):
    """Verify that a single-elevator system is valid."""

    elevator = mock_dependencies["elevators"][0]

    system = System(
        elevators=[elevator],
        scheduler="round_robin_scheduler"
    )

    assert system.num_elevators == 1
    assert system.elevators[0] is elevator


def test_different_served_floors(mock_dependencies):
    """Verify support for zoned and express elevators."""

    elevators = mock_dependencies["elevators"]

    elevators[0].served_floors = frozenset(range(10))
    elevators[1].served_floors = frozenset(
        {0} | set(range(10, 20))
    )

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert system.num_elevators == 2
    assert (
        system.elevators[0].served_floors
        != system.elevators[1].served_floors
    )


def test_different_elevator_capacities(mock_dependencies):
    """Verify that capacity belongs to each elevator."""

    elevators = mock_dependencies["elevators"]

    elevators[0].capacity = 4
    elevators[1].capacity = 12

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert system.elevators[0].capacity == 4
    assert system.elevators[1].capacity == 12


# ========================================================
# Invalid configuration
# ========================================================

def test_no_elevators():
    """An empty elevator collection must be rejected."""

    with pytest.raises(
        ValueError,
        match="At least one elevator is required"
    ):
        System(
            elevators=[],
            scheduler="round_robin_scheduler"
        )


def test_non_elevator_object():
    """System must reject non-Elevator objects."""

    with pytest.raises(
        TypeError,
        match="All elevators must be Elevator instances"
    ):
        System(
            elevators=[object()],
            scheduler="round_robin_scheduler"
        )


@pytest.mark.parametrize("bad_id", [-1, 2, 10])
def test_invalid_elevator_id(mock_dependencies, bad_id):
    """Elevator IDs must match their list indices."""

    mock_dependencies["elevators"][1].id = bad_id

    with pytest.raises(
        ValueError,
        match="Elevator IDs must match their list indices"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler="round_robin_scheduler"
        )


def test_invalid_scheduler(mock_dependencies):
    """Unknown scheduler names must be rejected."""

    mock_dependencies["get_scheduler"].return_value = None

    with pytest.raises(
        ValueError,
        match="Must specify valid scheduler"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler="invalid_scheduler"
        )


def test_scheduler_receives_system(system, mock_dependencies):
    """The scheduler constructor must receive System."""

    scheduler_class = (
        mock_dependencies["get_scheduler"].return_value
    )

    scheduler_class.assert_called_once_with(system)
    assert system.scheduler is mock_dependencies["scheduler"]


# ========================================================
# Scheduler access
# ========================================================

def test_get_scheduler_returns_existing_instance(
    system,
    mock_dependencies
):
    """
    Verify that get_scheduler() returns the existing
    scheduler instance without creating another.
    """

    scheduler = mock_dependencies["scheduler"]

    assert system.get_scheduler() is scheduler
    assert system.get_scheduler() is system.get_scheduler()

    mock_dependencies[
        "get_scheduler"
    ].return_value.assert_called_once_with(system)


# ========================================================
# Elevator eligibility
# ========================================================

def test_can_serve_first_elevator(system, passenger):
    """Stop searching after the first eligible elevator."""

    assert system.can_serve(passenger) is True

    system.elevators[0].can_serve.assert_called_once_with(
        passenger
    )

    system.elevators[1].can_serve.assert_not_called()


def test_can_serve_second_elevator(system, passenger):
    """Check subsequent elevators when the first is ineligible."""

    system.elevators[0].served_floors = frozenset(range(5))

    assert system.can_serve(passenger) is True

    system.elevators[0].can_serve.assert_called_once_with(
        passenger
    )

    system.elevators[1].can_serve.assert_called_once_with(
        passenger
    )


def test_can_serve_no_elevator(system):
    """Reject journeys requiring transfers."""

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))
    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.can_serve(passenger) is False


def test_eligible_elevators_all(system, passenger):
    """Return all elevators when all can serve the journey."""

    assert system.eligible_elevators(passenger) == system.elevators


def test_eligible_elevators_subset(system, passenger):
    """Return only elevators serving both endpoints."""

    system.elevators[0].served_floors = frozenset(range(5))

    assert system.eligible_elevators(passenger) == [
        system.elevators[1]
    ]


def test_eligible_elevators_none(system):
    """Return an empty list when no elevator is eligible."""

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))
    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.eligible_elevators(passenger) == []


def test_cross_zone_requires_transfer(system):
    """Reject journeys spanning incompatible elevator zones."""

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))
    system.elevators[1].served_floors = frozenset(
        {0} | set(range(10, 20))
    )

    assert system.can_serve(passenger) is False
    assert system.eligible_elevators(passenger) == []

    with pytest.raises(
        ValueError,
        match="No elevator can serve this passenger"
    ):
        system.run([passenger])

    assert system.has_run is False


# ========================================================
# Passenger assignment
# ========================================================

def test_assign_elevator(system, mock_dependencies, passenger):
    """Verify selection, registration, and return value."""

    selected = system.elevators[0]

    result = system.assign_elevator(passenger)

    mock_dependencies[
        "scheduler"
    ].select_elevator.assert_called_once_with(passenger)

    selected.add_waiting_passenger.assert_called_once_with(
        passenger
    )

    assert result is selected


def test_assign_second_elevator(
    system,
    mock_dependencies,
    passenger
):
    """Verify that scheduler selection is respected."""

    selected = system.elevators[1]

    scheduler = mock_dependencies["scheduler"]

    scheduler.select_elevator.side_effect = None
    scheduler.select_elevator.return_value = selected

    result = system.assign_elevator(passenger)

    assert result is selected

    selected.add_waiting_passenger.assert_called_once_with(
        passenger
    )

    system.elevators[0].add_waiting_passenger.assert_not_called()


# ========================================================
# Simulation updates
# ========================================================

def test_update(system):
    """Verify that every elevator advances once per step."""

    events = system.update(0)

    for elevator in system.elevators:
        elevator.update.assert_called_once_with(0)

    assert len(events) == 2
    assert events[0]["elevator_id"] == 0
    assert events[1]["elevator_id"] == 1
    assert system.current_time == 1


def test_update_multiple_steps(system):
    """Verify chronological simulation clock advancement."""

    system.update(0)
    system.update(1)
    system.update(2)

    assert system.current_time == 3

    for elevator in system.elevators:
        assert elevator.update.call_count == 3


def test_update_invalid_time(system):
    """Reject updates that do not match the system clock."""

    with pytest.raises(
        ValueError,
        match="Unexpected simulation time"
    ):
        system.update(5)

    assert system.current_time == 0

    for elevator in system.elevators:
        elevator.update.assert_not_called()


def test_update_event_contents(system):
    """Verify that update events include elevator identity."""

    system.elevators[0].update.return_value = {
        "floor": 3,
        "boarded": ["P1"],
        "dropped_off": [],
        "moved": False,
    }

    events = system.update(0)

    assert events[0] == {
        "elevator_id": 0,
        "floor": 3,
        "boarded": ["P1"],
        "dropped_off": [],
        "moved": False,
    }


# ========================================================
# Pending work
# ========================================================

def test_no_pending_work(system):
    """Empty elevators should have no pending work."""

    assert not system.has_pending_work()


def test_pending_waiting_passengers(system):
    """Waiting passengers should count as pending work."""

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_onboard_passengers(system):
    """Onboard passengers should count as pending work."""

    system.elevators[1].has_onboard_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_work_cleared(system):
    """Pending work disappears after all queues are cleared."""

    system.elevators[0].has_waiting_passengers.return_value = True
    assert system.has_pending_work()

    system.elevators[0].has_waiting_passengers.return_value = False
    assert not system.has_pending_work()


# ========================================================
# Passenger request validation
# ========================================================

def test_duplicate_passenger_ids(system):
    """Reject duplicate passenger identifiers."""

    requests = [
        Passenger("P1", 0, 5, 0),
        Passenger("P1", 2, 8, 1),
    ]

    with pytest.raises(
        ValueError,
        match="Duplicate passenger ID"
    ):
        system.run(requests)

    assert system.has_run is False


@pytest.mark.parametrize(
    "source,destination",
    [(20, 5), (0, 20)]
)
def test_unserviceable_journey(
    system,
    source,
    destination
):
    """Reject journeys outside all elevator service areas."""

    passenger = Passenger("P1", source, destination, 0)

    with pytest.raises(
        ValueError,
        match="No elevator can serve this passenger"
    ):
        system.run([passenger])

    assert system.has_run is False


def test_already_boarded_passenger(system):
    """Reject passengers who have already boarded."""

    passenger = Passenger("P1", 0, 5, 0)
    passenger.board(0)

    with pytest.raises(
        ValueError,
        match="Passenger already boarded"
    ):
        system.run([passenger])


def test_invalid_max_time(system):
    """Reject nonpositive simulation limits."""

    with pytest.raises(
        ValueError,
        match="max_time must be positive"
    ):
        system.run([], max_time=0)


def test_negative_request_time(system):
    """Exercise System's independent request-time validation."""

    passenger = Mock(
        id="P1",
        source=0,
        destination=5,
        request_time=-1,
        is_waiting=True
    )

    with pytest.raises(
        ValueError,
        match="Invalid request time"
    ):
        system.run([passenger])

    assert system.has_run is False
    assert system.current_time == 0


def test_source_equals_destination(system):
    """Exercise System's source/destination validation."""

    passenger = Mock(
        id="P1",
        source=5,
        destination=5,
        request_time=0,
        is_waiting=True
    )

    with pytest.raises(
        ValueError,
        match="Source equals destination"
    ):
        system.run([passenger])

    assert system.has_run is False
    assert system.current_time == 0


# ========================================================
# System reset
# ========================================================

def test_reset_without_requests(system, mock_dependencies):
    """Reset system and components without passenger input."""

    system.current_time = 9
    system.has_run = True

    system.reset()

    assert system.current_time == 0
    assert system.has_run is False

    mock_dependencies[
        "scheduler"
    ].reset.assert_called_once_with()

    for elevator in system.elevators:
        elevator.reset.assert_called_once_with()


def test_reset_with_requests(
    system,
    passenger,
    mock_dependencies
):
    """Reset passenger lifecycle and all simulation components."""

    another = Passenger("P2", 3, 7, 1)

    passenger.board(0)
    passenger.dropoff(1)

    system.current_time = 12
    system.has_run = True

    system.reset([passenger, another])

    assert passenger.pickup_time is None
    assert passenger.dropoff_time is None
    assert passenger.is_waiting

    assert another.is_waiting

    assert system.current_time == 0
    assert system.has_run is False

    mock_dependencies[
        "scheduler"
    ].reset.assert_called_once_with()

    for elevator in system.elevators:
        elevator.reset.assert_called_once_with()


def test_reset_preserves_configuration(system):
    """Reset should preserve scheduler and elevator identities."""

    elevators = tuple(system.elevators)
    scheduler = system.get_scheduler()

    system.reset()

    assert tuple(system.elevators) == elevators
    assert system.get_scheduler() is scheduler
    assert system.num_elevators == 2


# ========================================================
# Simulation lifecycle
# ========================================================

def test_empty_simulation(system):
    """Empty simulations should produce empty result DataFrames."""

    elevator_dfs, passenger_df = system.run([])

    assert len(elevator_dfs) == 2

    for df in elevator_dfs:
        assert isinstance(df, pd.DataFrame)
        assert df.empty
        assert list(df.columns) == System.ELEVATOR_COLUMNS

    assert isinstance(passenger_df, pd.DataFrame)
    assert passenger_df.empty
    assert list(passenger_df.columns) == System.PASSENGER_COLUMNS

    # Successful execution automatically resets System.
    assert system.current_time == 0
    assert system.has_run is False

    for elevator in system.elevators:
        elevator.reset.assert_called_once_with()

    system.scheduler.reset.assert_called_once_with()


def test_run_twice(system):
    """Successful runs should permit reuse of the same System."""

    first_elevators, first_passengers = system.run([])

    assert system.current_time == 0
    assert system.has_run is False

    second_elevators, second_passengers = system.run([])

    assert system.current_time == 0
    assert system.has_run is False

    assert len(first_elevators) == len(second_elevators) == 2
    assert first_passengers.empty
    assert second_passengers.empty

    assert system.scheduler.reset.call_count == 2

    for elevator in system.elevators:
        assert elevator.reset.call_count == 2


def test_run_after_manual_update(system):
    """A run cannot begin when the simulation clock is nonzero."""

    system.update(0)

    with pytest.raises(
        ValueError,
        match="Simulation has already started"
    ):
        system.run([])


# ========================================================
# Simulation timeout
# ========================================================

def test_simulation_timeout(system):
    """Verify timeout behavior for a future passenger request."""

    passenger = Passenger("P1", 0, 5, 100)

    with pytest.raises(
        RuntimeError,
        match="Simulation exceeded maximum time"
    ):
        system.run([passenger], max_time=5)

    assert system.has_run is True
    assert system.current_time == 5


def test_timeout_does_not_automatically_reset(system):
    """Failed runs retain their state until explicit reset."""

    request = Passenger("late", 0, 1, 20)

    with pytest.raises(
        RuntimeError,
        match="maximum time"
    ):
        system.run([request], max_time=2)

    assert system.current_time == 2
    assert system.has_run is True

    system.scheduler.reset.assert_not_called()

    for elevator in system.elevators:
        elevator.reset.assert_not_called()

    system.reset([request])

    assert system.current_time == 0
    assert system.has_run is False


# ========================================================
# DataFrame generation
# ========================================================

def test_run_generates_dataframes(system, passenger):
    """
    Verify that completed simulation results are returned
    correctly even though the system resets automatically.
    """

    elevator = system.elevators[0]

    def complete_passenger(current_time):
        passenger.board(current_time)
        passenger.dropoff(current_time + 1)

        elevator.current_floor = 5

        return {
            "floor": 5,
            "boarded": [passenger],
            "dropped_off": [passenger],
            "moved": False,
        }

    elevator.update.side_effect = complete_passenger

    elevator.has_waiting_passengers.return_value = False
    elevator.has_onboard_passengers.return_value = False

    elevator_dfs, passenger_df = system.run([passenger])

    assert len(elevator_dfs) == 2

    for df in elevator_dfs:
        assert list(df.columns) == System.ELEVATOR_COLUMNS

    assert list(passenger_df.columns) == System.PASSENGER_COLUMNS
    assert len(passenger_df) == 1

    row = passenger_df.iloc[0]

    assert row["passenger_id"] == "P1"
    assert row["elevator_id"] == 0
    assert row["source"] == 0
    assert row["destination"] == 5

    assert row["pickup_time"] == 0
    assert row["dropoff_time"] == 1
    assert row["wait_time"] == 0
    assert row["travel_time"] == 1
    assert row["total_time"] == 1

    # Passenger state is reset after reporting.
    assert passenger.pickup_time is None
    assert passenger.dropoff_time is None

    assert system.current_time == 0
    assert system.has_run is False

    elevator.reset.assert_called_once_with()
    system.scheduler.reset.assert_called_once_with()


def test_run_resets_passenger_only_after_reporting(
    system,
    passenger
):
    """Verify that the DataFrame retains completed trip values."""

    elevator = system.elevators[0]

    def finish(time):
        passenger.board(time)
        passenger.dropoff(time + 2)

        return {
            "boarded": [passenger],
            "dropped_off": [passenger],
        }

    elevator.update.side_effect = finish

    _, result = system.run([passenger])

    assert result.iloc[0]["dropoff_time"] == 2
    assert result.iloc[0]["total_time"] == 2

    assert passenger.pickup_time is None
    assert passenger.dropoff_time is None


# ========================================================
# String representation
# ========================================================

def test_string_representation(system):
    """Verify that System joins elevator descriptions."""

    system.elevators = [
        "Elevator 0",
        "Elevator 1"
    ]

    assert str(system) == "Elevator 0\nElevator 1"
