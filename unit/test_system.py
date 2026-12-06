from unittest.mock import Mock

import pandas as pd
import pytest

from src.elevator import Elevator
from src.passenger import Passenger
from src.system import System
from src.schedulers.base_scheduler import BaseScheduler
from src.schedulers.round_robin_scheduler import RoundRobinScheduler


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

    A BaseScheduler-spec mock is passed directly into System
    so these tests isolate System from scheduling logic.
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

    # System receives an instantiated scheduler.
    # Mock(spec=BaseScheduler) passes isinstance()
    # and exposes set_system(), select_elevator(), reset().
    scheduler = Mock(spec=BaseScheduler)
    scheduler.select_elevator.side_effect = (
        lambda passenger: elevators[0]
    )

    return {
        "elevators": elevators,
        "scheduler": scheduler,
    }


@pytest.fixture
def system(mock_dependencies):
    """
    Create a System with two mocked elevators
    and an instantiated scheduler.
    """

    return System(
        elevators=mock_dependencies["elevators"],
        scheduler=mock_dependencies["scheduler"]
    )


@pytest.fixture
def passenger():
    """
    Create a passenger requesting travel
    from floor 0 to floor 5 at time zero.
    """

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
    """
    Verify initial System configuration and state.

    System must retain the supplied scheduler object
    and attach itself using set_system().
    """

    assert system.num_elevators == 2
    assert not hasattr(system, "num_floors")
    assert not hasattr(system, "served_floors")

    assert system.elevators == mock_dependencies["elevators"]
    assert system.elevators is not mock_dependencies["elevators"]

    assert system.current_time == 0
    assert system.has_run is False

    assert system.scheduler is mock_dependencies["scheduler"]

    mock_dependencies[
        "scheduler"
    ].set_system.assert_called_once_with(system)


def test_constructor_copies_elevator_list(mock_dependencies):
    """
    Verify that System makes a shallow copy of
    the supplied elevator collection.
    """

    original = mock_dependencies["elevators"]

    system = System(
        elevators=original,
        scheduler=mock_dependencies["scheduler"]
    )

    assert system.elevators[0] is original[0]
    assert system.elevators[1] is original[1]

    original.clear()

    assert len(system.elevators) == 2


def test_constructor_accepts_tuple(mock_dependencies):
    """
    Verify that tuples are accepted as elevator collections
    and converted to lists internally.
    """

    elevators = tuple(mock_dependencies["elevators"])

    system = System(
        elevators=elevators,
        scheduler=mock_dependencies["scheduler"]
    )

    assert isinstance(system.elevators, list)
    assert system.elevators == list(elevators)


def test_single_elevator(mock_dependencies):
    """
    Verify that a System containing one elevator is valid.
    """

    elevator = mock_dependencies["elevators"][0]

    system = System(
        elevators=[elevator],
        scheduler=mock_dependencies["scheduler"]
    )

    assert system.num_elevators == 1
    assert system.elevators[0] is elevator


def test_different_served_floors(mock_dependencies):
    """
    Verify that System supports elevators serving
    different sets of floors.

    This enables zoned and express elevator configurations.
    """

    elevators = mock_dependencies["elevators"]

    elevators[0].served_floors = frozenset(range(10))
    elevators[1].served_floors = frozenset(
        {0} | set(range(10, 20))
    )

    system = System(
        elevators=elevators,
        scheduler=mock_dependencies["scheduler"]
    )

    assert system.num_elevators == 2
    assert (
        system.elevators[0].served_floors
        != system.elevators[1].served_floors
    )


def test_different_elevator_capacities(mock_dependencies):
    """
    Verify that elevator capacities are defined
    independently for each Elevator object.
    """

    elevators = mock_dependencies["elevators"]

    elevators[0].capacity = 4
    elevators[1].capacity = 12

    system = System(
        elevators=elevators,
        scheduler=mock_dependencies["scheduler"]
    )

    assert system.elevators[0].capacity == 4
    assert system.elevators[1].capacity == 12


# ========================================================
# Invalid configuration
# ========================================================

def test_no_elevators():
    """
    An empty elevator collection must be rejected.
    """

    with pytest.raises(
        ValueError,
        match="At least one elevator is required"
    ):
        System(
            elevators=[],
            scheduler=Mock(spec=BaseScheduler)
        )


def test_non_elevator_object():
    """
    System must reject objects that are not Elevator instances.
    """

    with pytest.raises(
        TypeError,
        match="All elevators must be Elevator instances"
    ):
        System(
            elevators=[object()],
            scheduler=Mock(spec=BaseScheduler)
        )


@pytest.mark.parametrize(
    "bad_id",
    [-1, 2, 10]
)
def test_invalid_elevator_id(mock_dependencies, bad_id):
    """
    Elevator IDs must match their indices
    in the supplied elevator collection.
    """

    mock_dependencies["elevators"][1].id = bad_id

    with pytest.raises(
        ValueError,
        match="Elevator IDs must match their list indices"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler=mock_dependencies["scheduler"]
        )


@pytest.mark.parametrize(
    "invalid_scheduler",
    [
        "round_robin_scheduler",
        RoundRobinScheduler,
        None,
        object(),
    ]
)
def test_invalid_scheduler(
    mock_dependencies,
    invalid_scheduler
):
    """
    System must reject:
      - Scheduler names.
      - Scheduler classes.
      - None.
      - Unrelated objects.

    Only instantiated BaseScheduler objects are accepted.
    """

    with pytest.raises(
        TypeError,
        match="Scheduler must be a BaseScheduler instance"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler=invalid_scheduler
        )


def test_scheduler_receives_system(system, mock_dependencies):
    """
    Verify that System attaches itself to the scheduler
    using set_system().

    The scheduler constructor is not called by System.
    """

    scheduler = mock_dependencies["scheduler"]

    scheduler.set_system.assert_called_once_with(system)

    assert system.scheduler is scheduler


def test_scheduler_attachment_failure(mock_dependencies):
    """
    Verify that an exception raised by set_system()
    propagates to the caller.

    This prevents silently accepting a scheduler
    already attached to another System.
    """

    scheduler = mock_dependencies["scheduler"]

    scheduler.set_system.side_effect = ValueError(
        "Scheduler is already attached to another System"
    )

    with pytest.raises(
        ValueError,
        match="already attached"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler=scheduler
        )


def test_scheduler_is_not_reconstructed(mock_dependencies):
    """
    Verify that System retains the exact scheduler
    object supplied by the caller.

    System must not construct another scheduler.
    """

    scheduler = mock_dependencies["scheduler"]

    system = System(
        elevators=mock_dependencies["elevators"],
        scheduler=scheduler
    )

    assert system.get_scheduler() is scheduler

    scheduler.set_system.assert_called_once_with(system)


# ========================================================
# Scheduler access
# ========================================================

def test_get_scheduler_returns_existing_instance(
    system,
    mock_dependencies
):
    """
    Verify that get_scheduler() returns the existing
    scheduler instance rather than constructing another.
    """

    scheduler = mock_dependencies["scheduler"]

    assert system.get_scheduler() is scheduler
    assert system.get_scheduler() is system.get_scheduler()

    scheduler.set_system.assert_called_once_with(system)


# ========================================================
# Elevator eligibility
# ========================================================

def test_can_serve_first_elevator(system, passenger):
    """
    Verify that can_serve() stops searching after
    finding the first eligible elevator.
    """

    assert system.can_serve(passenger) is True

    system.elevators[0].can_serve.assert_called_once_with(
        passenger
    )

    system.elevators[1].can_serve.assert_not_called()


def test_can_serve_second_elevator(system, passenger):
    """
    Verify that subsequent elevators are checked
    when the first elevator is ineligible.
    """

    system.elevators[0].served_floors = frozenset(range(5))

    assert system.can_serve(passenger) is True

    system.elevators[0].can_serve.assert_called_once_with(
        passenger
    )

    system.elevators[1].can_serve.assert_called_once_with(
        passenger
    )


def test_can_serve_no_elevator(system):
    """
    Verify that journeys requiring transfers are rejected.
    """

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))
    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.can_serve(passenger) is False


def test_eligible_elevators_all(system, passenger):
    """
    Verify that all elevators are returned when
    all can serve the requested journey.
    """

    assert system.eligible_elevators(
        passenger
    ) == system.elevators


def test_eligible_elevators_subset(system, passenger):
    """
    Verify that only elevators serving both
    passenger endpoints are returned.
    """

    system.elevators[0].served_floors = frozenset(range(5))

    assert system.eligible_elevators(passenger) == [
        system.elevators[1]
    ]


def test_eligible_elevators_none(system):
    """
    Verify that an empty list is returned when
    no elevator can serve the journey.
    """

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))
    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.eligible_elevators(passenger) == []


def test_cross_zone_requires_transfer(system):
    """
    Verify that journeys spanning incompatible
    elevator zones are rejected.
    """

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

def test_assign_elevator(
    system,
    mock_dependencies,
    passenger
):
    """
    Verify that System:
      1. Invokes the scheduler.
      2. Registers the passenger with the selected elevator.
      3. Returns the selected elevator.
    """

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
    """
    Verify that System respects the elevator selected
    by the scheduler.
    """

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
    """
    Verify that every elevator advances once per
    simulation time step.
    """

    events = system.update(0)

    for elevator in system.elevators:
        elevator.update.assert_called_once_with(0)

    assert len(events) == 2
    assert events[0]["elevator_id"] == 0
    assert events[1]["elevator_id"] == 1
    assert system.current_time == 1


def test_update_multiple_steps(system):
    """
    Verify chronological simulation clock advancement.
    """

    system.update(0)
    system.update(1)
    system.update(2)

    assert system.current_time == 3

    for elevator in system.elevators:
        assert elevator.update.call_count == 3


def test_update_invalid_time(system):
    """
    Verify that updates must match the current
    simulation clock.
    """

    with pytest.raises(
        ValueError,
        match="Unexpected simulation time"
    ):
        system.update(5)

    assert system.current_time == 0

    for elevator in system.elevators:
        elevator.update.assert_not_called()


def test_update_event_contents(system):
    """
    Verify that update events include the elevator ID
    and all event information returned by Elevator.update().
    """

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
    """
    Verify that empty elevators have no pending work.
    """

    assert not system.has_pending_work()


def test_pending_waiting_passengers(system):
    """
    Verify that waiting passengers count as pending work.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_onboard_passengers(system):
    """
    Verify that onboard passengers count as pending work.
    """

    system.elevators[1].has_onboard_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_work_cleared(system):
    """
    Verify that pending work disappears after all
    passenger queues have been cleared.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()

    system.elevators[0].has_waiting_passengers.return_value = False

    assert not system.has_pending_work()


# ========================================================
# Passenger request validation
# ========================================================

def test_duplicate_passenger_ids(system):
    """
    Verify that duplicate passenger identifiers
    are rejected before simulation begins.
    """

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
    [
        (20, 5),
        (0, 20),
    ]
)
def test_unserviceable_journey(
    system,
    source,
    destination
):
    """
    Verify that journeys outside every elevator's
    service area are rejected.
    """

    passenger = Passenger(
        "P1",
        source,
        destination,
        0
    )

    with pytest.raises(
        ValueError,
        match="No elevator can serve this passenger"
    ):
        system.run([passenger])

    assert system.has_run is False


def test_already_boarded_passenger(system):
    """
    Verify that a passenger who has already boarded
    cannot be submitted as a new request.
    """

    passenger = Passenger("P1", 0, 5, 0)
    passenger.board(0)

    with pytest.raises(
        ValueError,
        match="Passenger already boarded"
    ):
        system.run([passenger])


def test_invalid_max_time(system):
    """
    Verify that the simulation time limit
    must be strictly positive.
    """

    with pytest.raises(
        ValueError,
        match="max_time must be positive"
    ):
        system.run([], max_time=0)


def test_negative_request_time(system):
    """
    Verify System's independent request-time validation.

    A mocked passenger bypasses Passenger constructor
    validation so this branch can be tested directly.
    """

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
    """
    Verify that a request with identical source and
    destination floors is rejected.
    """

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
    """
    Verify that reset() restores the simulation clock,
    execution status, elevators, and scheduler.
    """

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
    """
    Verify that reset() restores passenger lifecycle
    state in addition to System and elevator state.
    """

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
    """
    Verify that reset() preserves the original
    scheduler and elevator objects.
    """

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
    """
    Verify that an empty simulation produces empty
    DataFrames with the correct column definitions.

    Successful execution automatically resets System.
    """

    elevator_dfs, passenger_df = system.run([])

    assert len(elevator_dfs) == 2

    for df in elevator_dfs:
        assert isinstance(df, pd.DataFrame)
        assert df.empty
        assert list(df.columns) == System.ELEVATOR_COLUMNS

    assert isinstance(passenger_df, pd.DataFrame)
    assert passenger_df.empty
    assert list(passenger_df.columns) == System.PASSENGER_COLUMNS

    assert system.current_time == 0
    assert system.has_run is False

    for elevator in system.elevators:
        elevator.reset.assert_called_once_with()

    system.scheduler.reset.assert_called_once_with()


def test_run_twice(system):
    """
    Verify that the same System can execute multiple
    successful simulations.

    The scheduler and elevators are reset after each run.
    """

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
    """
    Verify that a simulation cannot begin when
    the simulation clock is already nonzero.
    """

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
    """
    Verify that a simulation exceeding max_time
    raises RuntimeError.
    """

    passenger = Passenger("P1", 0, 5, 100)

    with pytest.raises(
        RuntimeError,
        match="Simulation exceeded maximum time"
    ):
        system.run([passenger], max_time=5)

    assert system.has_run is True
    assert system.current_time == 5


def test_timeout_does_not_automatically_reset(system):
    """
    Verify that failed simulations retain their state
    until reset() is called explicitly.
    """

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
    Verify that completed passenger information is
    recorded before the simulation automatically resets.

    The returned DataFrames must retain completed trip
    information after passenger state is cleared.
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
    """
    Verify that passenger trip information is preserved
    in the DataFrame before Passenger.reset() is called.
    """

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
    """
    Verify that System.__str__() joins elevator
    descriptions using newline separators.
    """

    system.elevators = [
        "Elevator 0",
        "Elevator 1"
    ]

    assert str(system) == "Elevator 0\nElevator 1"
