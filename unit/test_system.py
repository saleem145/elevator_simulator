
from unittest.mock import Mock, patch

import pandas as pd
import pytest

from src.elevator import Elevator
from src.passenger import Passenger
from src.system import System


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def mock_dependencies():
    """
    Create two mocked elevators and a mocked scheduler.

    Both elevators initially serve floors 0 through 19.

    Mock(spec=Elevator) isolates System from the actual
    elevator movement and direction heuristic logic.

    The scheduler factory is also mocked so that System
    can be tested independently of scheduling algorithms.
    """

    elevators = []

    for i, floor in enumerate((0, 19)):

        # Create a mock that behaves like an Elevator.
        elevator = Mock(spec=Elevator)

        # Elevator identity and configuration.
        elevator.id = i
        elevator.served_floors = frozenset(range(20))
        elevator.current_floor = floor
        elevator.direction = Elevator.IDLE

        # Simulate the real Elevator.can_serve() behavior.
        #
        # Capture elevator using a default argument to avoid
        # Python's late-binding behavior in closures.
        elevator.can_serve.side_effect = (
            lambda passenger, e=elevator: (
                passenger.source in e.served_floors
                and passenger.destination in e.served_floors
            )
        )

        # Default passenger counts.
        elevator.travelling_passenger_count.return_value = 0
        elevator.waiting_passenger_count.return_value = 0

        # By default, elevators have no pending work.
        elevator.has_waiting_passengers.return_value = False
        elevator.has_onboard_passengers.return_value = False

        # Default elevator update event.
        elevator.update.return_value = {
            "floor": floor,
            "boarded": [],
            "dropped_off": [],
            "moved": False,
        }

        elevators.append(elevator)

    # --------------------------------------------------------
    # Mock scheduler factory
    # --------------------------------------------------------

    # System resolves its scheduler using get_scheduler().
    #
    # Replace the factory to isolate System from the
    # actual scheduling implementations.
    with patch("src.system.get_scheduler") as mock_factory:

        scheduler = Mock()

        # get_scheduler() returns a scheduler class.
        #
        # Calling that class constructs our mocked scheduler.
        mock_factory.return_value = Mock(
            return_value=scheduler
        )

        # By default, assign passengers to elevator zero.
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
    """
    Create a fresh System with two supplied elevators.

    System accepts:
      - elevators
      - scheduler

    The scheduler receives the System instance rather
    than the elevator collection.
    """

    return System(
        elevators=mock_dependencies["elevators"],
        scheduler="round_robin_scheduler"
    )


@pytest.fixture
def passenger():
    """
    Create a valid passenger travelling from floor 0
    to floor 5 at simulation time zero.
    """

    return Passenger(
        passenger_id="P1",
        source=0,
        destination=5,
        request_time=0
    )


# --------------------------------------------------------
# Constructor tests
# --------------------------------------------------------

def test_initialization(system, mock_dependencies):
    """
    Verify that System initializes its elevator collection,
    scheduler, simulation clock, and execution status.

    System must not maintain num_floors or served_floors.
    """

    assert system.num_elevators == 2

    # Floor configuration belongs to individual elevators.
    assert not hasattr(system, "num_floors")
    assert not hasattr(system, "served_floors")

    # Verify the elevator collection.
    assert system.elevators == mock_dependencies["elevators"]

    # System creates a shallow copy of the supplied list.
    assert system.elevators is not mock_dependencies["elevators"]

    # Verify initial simulation state.
    assert system.current_time == 0
    assert system.has_run is False

    # Verify scheduler lookup.
    mock_dependencies["get_scheduler"].assert_called_once_with(
        "round_robin_scheduler"
    )

    # Verify the scheduler instance is stored.
    assert system.scheduler is mock_dependencies["scheduler"]


def test_constructor_copies_elevator_list(mock_dependencies):
    """
    Verify that System makes a shallow copy of the elevator list.

    Modifying the caller's list must not change the collection
    stored inside System.

    The Elevator objects themselves are not copied.
    """

    original = mock_dependencies["elevators"]

    system = System(
        elevators=original,
        scheduler="round_robin_scheduler"
    )

    # Verify that the same elevator objects are retained.
    assert system.elevators[0] is original[0]
    assert system.elevators[1] is original[1]

    # Modify the caller's list.
    original.clear()

    # System must still retain both elevators.
    assert len(system.elevators) == 2


def test_constructor_accepts_tuple(mock_dependencies):
    """
    Verify that System accepts other iterable collections,
    including tuples, and converts them into a list.
    """

    elevators = tuple(mock_dependencies["elevators"])

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert isinstance(system.elevators, list)
    assert system.elevators == list(elevators)


def test_single_elevator(mock_dependencies):
    """
    Verify that a System can manage a single elevator.

    The number of elevators is derived from the supplied list.
    """

    elevator = mock_dependencies["elevators"][0]

    system = System(
        elevators=[elevator],
        scheduler="round_robin_scheduler"
    )

    assert system.num_elevators == 1
    assert system.elevators[0] is elevator

    assert not hasattr(system, "num_floors")


def test_different_served_floors(mock_dependencies):
    """
    Verify that System accepts elevators with different
    service areas.

    This is required for zoning and express elevators.
    """

    elevators = mock_dependencies["elevators"]

    # Elevator 0 serves the lower zone.
    elevators[0].served_floors = frozenset(range(10))

    # Elevator 1 serves the lobby and upper zone.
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
    """
    Verify that elevators may have different capacities.

    Capacity belongs to Elevator, not System.
    """

    elevators = mock_dependencies["elevators"]

    elevators[0].capacity = 4
    elevators[1].capacity = 12

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert system.elevators[0].capacity == 4
    assert system.elevators[1].capacity == 12


# --------------------------------------------------------
# Invalid system configuration
# --------------------------------------------------------

def test_no_elevators():
    """
    Verify that an empty elevator collection is rejected.

    System requires at least one elevator to operate.
    """

    with pytest.raises(
        ValueError,
        match="At least one elevator is required"
    ):
        System(
            elevators=[],
            scheduler="round_robin_scheduler"
        )


def test_non_elevator_object():
    """
    Verify that System rejects objects that are not
    instances of Elevator.
    """

    with pytest.raises(
        TypeError,
        match="All elevators must be Elevator instances"
    ):
        System(
            elevators=[object()],
            scheduler="round_robin_scheduler"
        )


@pytest.mark.parametrize(
    "bad_id",
    [-1, 2, 10]
)
def test_invalid_elevator_id(mock_dependencies, bad_id):
    """
    Verify that elevator IDs must match list indices.

    This ensures that elevator IDs correspond to the
    order of output DataFrames.
    """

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
    """
    Verify that System rejects unknown scheduler names.

    get_scheduler() returns None for unsupported schedulers.
    """

    mock_dependencies["get_scheduler"].return_value = None

    with pytest.raises(
        ValueError,
        match="Must specify valid scheduler"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler="invalid_scheduler"
        )


# --------------------------------------------------------
# Scheduler initialization
# --------------------------------------------------------

def test_scheduler_receives_system(
    system,
    mock_dependencies
):
    """
    Verify that System passes itself to the scheduler
    constructor rather than passing the elevator list.

    The scheduler needs access to System so it can:
      - Retrieve all elevators.
      - Determine which elevators are eligible.
      - Select an elevator capable of serving a passenger
        without requiring a transfer.

    This test verifies the constructor interface used
    by all scheduling algorithms.
    """

    # Retrieve the mocked scheduler class returned
    # by get_scheduler().
    scheduler_class = (
        mock_dependencies["get_scheduler"].return_value
    )

    # Verify that the scheduler was constructed with
    # the System instance itself.
    scheduler_class.assert_called_once_with(system)

    # Verify that System stores the scheduler instance
    # returned by the constructor.
    assert system.scheduler is mock_dependencies["scheduler"]


# --------------------------------------------------------
# Direct journey eligibility
# --------------------------------------------------------

def test_can_serve_first_elevator(system, passenger):
    """
    Verify that System.can_serve() returns True when
    the first elevator can complete the journey.

    any() should stop checking after finding a match.
    """

    assert system.can_serve(passenger) is True

    system.elevators[0].can_serve.assert_called_once_with(
        passenger
    )

    # The second elevator should not be checked.
    system.elevators[1].can_serve.assert_not_called()


def test_can_serve_second_elevator(system, passenger):
    """
    Verify that System checks later elevators when
    the first elevator cannot serve the passenger.
    """

    # Elevator 0 cannot serve destination floor 5.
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
    Verify that System.can_serve() returns False when
    no elevator can complete the journey directly.
    """

    passenger = Passenger("P2", 2, 18, 0)

    # Elevator 0 serves floors 0-9.
    system.elevators[0].served_floors = frozenset(range(10))

    # Elevator 1 serves floors 10-19.
    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.can_serve(passenger) is False


def test_eligible_elevators_all(system, passenger):
    """
    Verify that eligible_elevators() returns all elevators
    when every elevator serves the passenger's journey.
    """

    eligible = system.eligible_elevators(passenger)

    assert eligible == system.elevators


def test_eligible_elevators_subset(system, passenger):
    """
    Verify that only elevators serving both the source
    and destination are returned.

    Elevator 0 serves floors 0-4.
    Elevator 1 serves floors 0-19.

    Passenger travels from floor 0 to floor 5.
    """

    system.elevators[0].served_floors = frozenset(range(5))

    eligible = system.eligible_elevators(passenger)

    assert eligible == [system.elevators[1]]


def test_eligible_elevators_none(system):
    """
    Verify that eligible_elevators() returns an empty
    list when no direct elevator journey is possible.
    """

    passenger = Passenger("P2", 2, 18, 0)

    system.elevators[0].served_floors = frozenset(range(10))

    system.elevators[1].served_floors = frozenset(
        range(10, 20)
    )

    assert system.eligible_elevators(passenger) == []


def test_cross_zone_requires_transfer(system):
    """
    Verify that a cross-zone journey is rejected.

    Both endpoints are served somewhere in the building,
    but no single elevator serves both floors.

    Transfers are not yet supported by System.
    """

    passenger = Passenger("P2", 2, 18, 0)

    # Lower-zone elevator.
    system.elevators[0].served_floors = frozenset(
        {0} | set(range(1, 10))
    )

    # Upper-zone elevator.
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

    # Validation fails before the simulation begins.
    assert system.has_run is False


# --------------------------------------------------------
# Elevator assignment
# --------------------------------------------------------

def test_assign_elevator(
    system,
    mock_dependencies,
    passenger
):
    """
    Verify that System:
      1. Calls the scheduler to select an elevator.
      2. Registers the passenger with the selected elevator.
      3. Returns the selected elevator.
    """

    selected = system.elevators[0]

    result = system.assign_elevator(passenger)

    mock_dependencies[
        "scheduler"
    ].select_elevator.assert_called_once_with(
        passenger
    )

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
    Verify that System uses the scheduler's selected elevator
    rather than always assigning elevator zero.
    """

    selected = system.elevators[1]

    # Override the scheduler's default selection.
    mock_dependencies[
        "scheduler"
    ].select_elevator.side_effect = None

    mock_dependencies[
        "scheduler"
    ].select_elevator.return_value = selected

    result = system.assign_elevator(passenger)

    assert result is selected

    selected.add_waiting_passenger.assert_called_once_with(
        passenger
    )

    system.elevators[0].add_waiting_passenger.assert_not_called()


# --------------------------------------------------------
# Simulation update
# --------------------------------------------------------

def test_update(system):
    """
    Verify that each elevator is updated exactly once
    and the simulation clock advances.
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
    Verify that successive updates advance the clock
    in chronological order.
    """

    system.update(0)
    system.update(1)
    system.update(2)

    assert system.current_time == 3

    for elevator in system.elevators:
        assert elevator.update.call_count == 3


def test_update_invalid_time(system):
    """
    Verify that System rejects unexpected timestamps
    without updating any elevators.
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
    Verify that update() preserves elevator event fields
    while adding the corresponding elevator ID.
    """

    system.elevators[0].update.return_value = {
        "floor": 3,
        "boarded": ["P1"],
        "dropped_off": [],
        "moved": False
    }

    events = system.update(0)

    assert events[0] == {
        "elevator_id": 0,
        "floor": 3,
        "boarded": ["P1"],
        "dropped_off": [],
        "moved": False
    }


# --------------------------------------------------------
# Pending work
# --------------------------------------------------------

def test_no_pending_work(system):
    """
    Verify that an empty system has no pending work.
    """

    assert not system.has_pending_work()


def test_pending_waiting_passengers(system):
    """
    Verify that waiting passengers cause System
    to report pending work.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_onboard_passengers(system):
    """
    Verify that onboard passengers cause System
    to report pending work.
    """

    system.elevators[1].has_onboard_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_work_cleared(system):
    """
    Verify that pending work disappears after
    all elevators become empty.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()

    system.elevators[0].has_waiting_passengers.return_value = False

    assert not system.has_pending_work()


# --------------------------------------------------------
# Passenger request validation
# --------------------------------------------------------

def test_duplicate_passenger_ids(system):
    """
    Verify that duplicate passenger identifiers are rejected
    before the simulation starts.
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
    Verify that unsupported source or destination floors
    are rejected through System.can_serve().

    System no longer uses building-wide floor boundaries.
    """

    passenger = Passenger("P1", source, destination, 0)

    with pytest.raises(
        ValueError,
        match="No elevator can serve this passenger without transfer"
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
    Verify that max_time must be positive.
    """

    with pytest.raises(
        ValueError,
        match="max_time must be positive"
    ):
        system.run([], max_time=0)


def test_negative_request_time(system):
    """
    Verify that System rejects negative request times.

    Passenger itself already validates this, so use a mock
    to reach System's independent validation branch.
    """

    passenger = Mock()

    passenger.id = "P1"
    passenger.source = 0
    passenger.destination = 5
    passenger.request_time = -1
    passenger.is_waiting = True

    with pytest.raises(
        ValueError,
        match="Invalid request time"
    ):
        system.run([passenger])

    assert system.has_run is False
    assert system.current_time == 0


def test_source_equals_destination(system):
    """
    Verify that System rejects identical source and
    destination floors.

    Use a mock because Passenger rejects this configuration
    during its own initialization.
    """

    passenger = Mock()

    passenger.id = "P1"
    passenger.source = 5
    passenger.destination = 5
    passenger.request_time = 0
    passenger.is_waiting = True

    with pytest.raises(
        ValueError,
        match="Source equals destination"
    ):
        system.run([passenger])

    assert system.has_run is False
    assert system.current_time == 0


# --------------------------------------------------------
# Simulation lifecycle
# --------------------------------------------------------

def test_empty_simulation(system):
    """
    Verify that an empty simulation returns correctly
    structured DataFrames without advancing time.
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
    assert system.has_run is True


def test_run_twice(system):
    """
    Verify that the same System instance cannot
    execute more than one simulation.
    """

    system.run([])

    with pytest.raises(
        ValueError,
        match="Simulation has already started"
    ):
        system.run([])


def test_run_after_manual_update(system):
    """
    Verify that a simulation cannot begin after
    the system clock has already advanced.
    """

    system.update(0)

    with pytest.raises(
        ValueError,
        match="Simulation has already started"
    ):
        system.run([])


# --------------------------------------------------------
# Simulation timeout
# --------------------------------------------------------

def test_simulation_timeout(system):
    """
    Verify that a simulation stops at max_time.

    A passenger arriving after the time limit
    keeps the simulation active until timeout.
    """

    passenger = Passenger("P1", 0, 5, 100)

    with pytest.raises(
        RuntimeError,
        match="Simulation exceeded maximum time"
    ):
        system.run([passenger], max_time=5)

    assert system.has_run is True
    assert system.current_time == 5


# --------------------------------------------------------
# DataFrame generation
# --------------------------------------------------------

def test_run_generates_dataframes(system, passenger):
    """
    Verify that System produces elevator and passenger
    DataFrames with the expected schemas and values.

    The mocked elevator completes the trip during its
    first update, isolating System's reporting behavior.
    """

    elevator = system.elevators[0]

    def complete_passenger(current_time):
        """
        Simulate boarding and dropoff by updating
        the real Passenger object's timestamps.
        """

        passenger.board(current_time)
        passenger.dropoff(current_time + 1)

        elevator.current_floor = 5

        return {
            "floor": 5,
            "boarded": [passenger],
            "dropped_off": [passenger],
            "moved": False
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


# --------------------------------------------------------
# String representation
# --------------------------------------------------------

def test_string_representation(system):
    """
    Verify that System joins elevator string representations
    using newline separators.
    """

    # Replace the collection for this isolated formatting test.
    system.elevators = ["Elevator 0", "Elevator 1"]

    assert str(system) == "Elevator 0\nElevator 1"
