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
    Provide two mocked elevators and a mocked scheduler.

    System receives elevator objects rather than constructing
    them internally.

    Mock(spec=Elevator) allows the mocked elevators to satisfy
    System's isinstance(elevator, Elevator) check while letting
    tests control elevator behavior.

    Initial configuration:
      - Elevator 0: Floor 0
      - Elevator 1: Floor 19
      - Building: 20 floors

    Both elevators initially have no pending work.
    """

    elevators = []

    for i, floor in enumerate((0, 19)):

        # Create a mock that behaves like an Elevator.
        elevator = Mock(spec=Elevator)

        # Elevator identity and building configuration.
        elevator.id = i
        elevator.num_floors = 20

        # Initial elevator state.
        elevator.current_floor = floor
        elevator.direction = Elevator.IDLE

        # Default passenger counts.
        elevator.travelling_passenger_count.return_value = 0
        elevator.waiting_passenger_count.return_value = 0

        # By default, no passengers are waiting or onboard.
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

    # Mock the scheduler factory.
    #
    # Elevator construction is no longer performed by System.
    with patch("src.system.get_scheduler") as mock_get_scheduler:

        scheduler = Mock()

        # get_scheduler() returns a scheduler class.
        #
        # Calling that class constructs our mocked scheduler.
        mock_get_scheduler.return_value = Mock(
            return_value=scheduler
        )

        # By default, assign passengers to elevator zero.
        scheduler.select_elevator.side_effect = (
            lambda passenger: elevators[0]
        )

        yield {
            "get_scheduler": mock_get_scheduler,
            "scheduler": scheduler,
            "elevators": elevators,
        }


@pytest.fixture
def system(mock_dependencies):
    """
    Construct a fresh System using two supplied elevators.

    System now accepts only:
      - elevators
      - scheduler

    The number of elevators and building floor count
    are derived from the elevator objects.
    """

    return System(
        elevators=mock_dependencies["elevators"],
        scheduler="round_robin_scheduler",
    )


@pytest.fixture
def passenger():
    """
    Create a valid passenger request at simulation time zero.
    """

    return Passenger(
        passenger_id="P1",
        source=0,
        destination=5,
        request_time=0
    )


# --------------------------------------------------------
# System initialization
# --------------------------------------------------------

def test_initialization(system, mock_dependencies):
    """
    Verify that System:
      - Derives the building floor count.
      - Accepts the supplied elevators.
      - Derives the number of elevators.
      - Initializes the scheduler.
      - Initializes the simulation clock.
      - Has not yet executed a simulation.
    """

    # Building floor count comes from the first elevator.
    assert system.num_floors == 20

    # Number of elevators comes from the supplied collection.
    assert system.num_elevators == 2

    # System retains the supplied elevator objects.
    assert system.elevators == mock_dependencies["elevators"]

    # System creates a shallow copy of the list.
    assert system.elevators is not mock_dependencies["elevators"]

    # Initial simulation state.
    assert system.current_time == 0
    assert system.has_run is False

    # Verify that the scheduler factory was called correctly.
    mock_dependencies["get_scheduler"].assert_called_once_with(
        "round_robin_scheduler"
    )


def test_constructor_copies_elevator_list(mock_dependencies):
    """
    Verify that System makes a shallow copy of the
    supplied elevator collection.

    Modifying the caller's list after construction
    should not modify System's elevator list.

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

    # System still retains both elevators.
    assert len(system.elevators) == 2


def test_constructor_accepts_tuple(mock_dependencies):
    """
    Verify that System accepts a tuple of elevators.

    System converts the supplied iterable into a list.
    """

    elevators = tuple(mock_dependencies["elevators"])

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert isinstance(system.elevators, list)
    assert system.elevators == list(elevators)


# --------------------------------------------------------
# Derived building configuration
# --------------------------------------------------------

def test_num_floors_derived_from_first_elevator(
    mock_dependencies
):
    """
    Verify that System derives num_floors from the
    first elevator rather than receiving it as an
    explicit constructor argument.

    Both elevators are configured for a 52-floor building.
    """

    elevators = mock_dependencies["elevators"]

    # Change both elevators to use a 52-floor building.
    for elevator in elevators:
        elevator.num_floors = 52

    system = System(
        elevators=elevators,
        scheduler="round_robin_scheduler"
    )

    assert system.num_floors == 52
    assert system.num_elevators == 2


def test_single_elevator(mock_dependencies):
    """
    Verify that System supports a single elevator.

    The building floor count should be derived from
    that elevator, and the elevator count should be one.

    This is an important edge case because System
    no longer receives num_elevators explicitly.
    """

    elevator = mock_dependencies["elevators"][0]

    system = System(
        elevators=[elevator],
        scheduler="round_robin_scheduler"
    )

    assert system.num_floors == 20
    assert system.num_elevators == 1

    assert len(system.elevators) == 1
    assert system.elevators[0] is elevator


def test_different_elevator_capacities(mock_dependencies):
    """
    Verify that System accepts elevators with different
    passenger capacities.

    System does not enforce a common capacity because
    capacity belongs to individual elevators.

    This supports future heterogeneous elevator systems.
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

def test_no_elevators(mock_dependencies):
    """
    Verify that System rejects an empty elevator collection.

    The building floor count cannot be derived when
    no elevators are supplied.
    """

    with pytest.raises(
        ValueError,
        match="At least one elevator is required"
    ):
        System(
            elevators=[],
            scheduler="round_robin_scheduler"
        )


def test_non_elevator_object(mock_dependencies):
    """
    Verify that System rejects objects that are not
    instances of Elevator.

    This tests the constructor's type validation.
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
def test_invalid_elevator_id(
    mock_dependencies,
    bad_id
):
    """
    Verify that elevator IDs must match their positions
    in the supplied elevator list.

    The current System implementation requires:
      - Elevator 0 at index 0.
      - Elevator 1 at index 1.
      - And so on.

    This keeps elevator IDs consistent with the
    output DataFrame ordering.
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


def test_mismatched_elevator_floor_count(mock_dependencies):
    """
    Verify that all elevators must operate within
    the same building.

    Elevator 0 is configured for 20 floors.
    Elevator 1 is configured for 52 floors.

    The constructor should reject this configuration.
    """

    mock_dependencies["elevators"][1].num_floors = 52

    with pytest.raises(
        ValueError,
        match="All elevators must have the same number of floors"
    ):
        System(
            elevators=mock_dependencies["elevators"],
            scheduler="round_robin_scheduler"
        )


def test_invalid_scheduler(mock_dependencies):
    """
    Verify that System rejects an unknown scheduler.

    The scheduler factory returns None to indicate
    an unsupported scheduler name.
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


def test_scheduler_receives_elevators(
    system,
    mock_dependencies
):
    """
    Verify that the scheduler is constructed with
    the elevator collection stored by System.

    The scheduler needs access to all elevators
    to make passenger assignment decisions.
    """

    scheduler_class = (
        mock_dependencies["get_scheduler"].return_value
    )

    scheduler_class.assert_called_once_with(
        system.elevators
    )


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
      2. Registers the passenger with that elevator.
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
    Verify that System uses the elevator selected by
    the scheduler rather than always selecting elevator zero.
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
    Verify that update():
      - Advances every elevator exactly once.
      - Collects elevator events.
      - Increments the simulation clock.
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
    Verify that consecutive updates advance the
    simulation clock in chronological order.
    """

    system.update(0)
    system.update(1)
    system.update(2)

    assert system.current_time == 3

    for elevator in system.elevators:
        assert elevator.update.call_count == 3


def test_update_invalid_time(system):
    """
    Verify that an unexpected simulation time raises
    ValueError without advancing any elevator.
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
    Verify that update() preserves elevator event data
    and adds the corresponding elevator ID.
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
    Verify that waiting passengers cause the system
    to report pending work.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_onboard_passengers(system):
    """
    Verify that onboard passengers cause the system
    to report pending work.
    """

    system.elevators[1].has_onboard_passengers.return_value = True

    assert system.has_pending_work()


def test_pending_work_cleared(system):
    """
    Verify that pending work becomes False after
    all elevators report empty queues.
    """

    system.elevators[0].has_waiting_passengers.return_value = True

    assert system.has_pending_work()

    system.elevators[0].has_waiting_passengers.return_value = False

    assert not system.has_pending_work()


# --------------------------------------------------------
# Request validation
# --------------------------------------------------------

def test_duplicate_passenger_ids(system):
    """
    Verify that duplicate passenger IDs are rejected
    before the simulation begins.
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


def test_invalid_source_floor(system):
    """
    Verify that a passenger requesting pickup outside
    the building is rejected.
    """

    passenger = Passenger("P1", 20, 5, 0)

    with pytest.raises(
        ValueError,
        match="Invalid source floor"
    ):
        system.run([passenger])


def test_invalid_destination_floor(system):
    """
    Verify that a passenger requesting an invalid
    destination floor is rejected.
    """

    passenger = Passenger("P1", 0, 20, 0)

    with pytest.raises(
        ValueError,
        match="Invalid destination floor"
    ):
        system.run([passenger])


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
    Verify that System.run() rejects a passenger request
    with a negative request time.

    The real Passenger constructor already rejects negative
    request times, so we use a mock to bypass that validation.

    This isolates and tests System's own validation logic.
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

    # Validation should fail before the simulation starts.
    assert system.has_run is False
    assert system.current_time == 0


def test_source_equals_destination(system):
    """
    Verify that System.run() rejects a passenger whose
    source and destination floors are identical.

    The real Passenger constructor prevents this condition,
    so we use a mock passenger to test System's independent
    validation logic.

    Both floors are valid within the building, ensuring
    that the intended validation branch is reached.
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

    # Validation should fail before any elevator is assigned.
    assert system.has_run is False
    assert system.current_time == 0


# --------------------------------------------------------
# Simulation lifecycle
# --------------------------------------------------------

def test_empty_simulation(system):
    """
    Verify that an empty request list produces:
      - One empty DataFrame per elevator.
      - An empty passenger DataFrame.
      - No simulation time advancement.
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
    Verify that run() cannot begin after the system
    clock has already advanced.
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
    Verify that the simulation stops when max_time
    is exceeded.

    A request scheduled after max_time forces the
    simulation to continue until the time limit.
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
# DataFrame generation with controlled mocks
# --------------------------------------------------------

def test_run_generates_dataframes(system, passenger):
    """
    Verify that run() produces the expected elevator
    and passenger DataFrames.

    The mocked elevator completes the passenger trip
    during its first update.

    This tests System's orchestration and reporting,
    not the elevator movement algorithm.
    """

    elevator = system.elevators[0]

    def complete_passenger(current_time):
        """
        Simulate a completed passenger trip.

        The mock updates the real Passenger object's
        lifecycle timestamps.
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

    # Verify the number of DataFrames.
    assert len(elevator_dfs) == 2

    # Verify elevator DataFrame schema.
    for df in elevator_dfs:
        assert list(df.columns) == System.ELEVATOR_COLUMNS

    # Verify passenger DataFrame schema.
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
    Verify that System joins the string representations
    of its elevators using newline separators.

    Replace the mocked elevator collection with strings
    to isolate the formatting behavior of System.__str__().
    """

    # Replace the list only for this isolated formatting test.
    system.elevators = ["Elevator 0", "Elevator 1"]

    assert str(system) == "Elevator 0\nElevator 1"
