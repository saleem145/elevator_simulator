from unittest.mock import Mock, patch, call

import pandas as pd
import pytest

from src.passenger import Passenger
from src.system import System


# --------------------------------------------------------
# Fixtures
# --------------------------------------------------------

@pytest.fixture
def mock_dependencies():
    """
    Mock the Elevator class and scheduler factory.

    This isolates System from:
      - Elevator movement and passenger management.
      - Direction heuristic implementations.
      - Scheduler selection algorithms.

    The scheduler mock returns the first elevator by default.

    The Elevator mock accepts the initial_floor keyword argument
    introduced by the updated System constructor.
    """

    with (
        patch("src.system.Elevator") as mock_elevator_class,
        patch("src.system.get_scheduler") as mock_get_scheduler
    ):

        # Maintain a list of mock elevators created by System.
        elevators = []

        def create_elevator(
            elevator_id,
            capacity,
            num_floors,
            heuristic,
            initial_floor
        ):
            """
            Create a mocked elevator with the same constructor
            signature used by System.

            The mock records its initial floor so that tests
            can verify the elevator distribution algorithm.
            """

            elevator = Mock()

            elevator.id = elevator_id
            elevator.current_floor = initial_floor
            elevator.direction = ElevatorDirection.IDLE

            # Default passenger counts.
            elevator.travelling_passenger_count.return_value = 0
            elevator.waiting_passenger_count.return_value = 0

            # By default, no elevator has pending work.
            elevator.has_waiting_passengers.return_value = False
            elevator.has_onboard_passengers.return_value = False

            # Default update event.
            elevator.update.return_value = {
                "floor": initial_floor,
                "boarded": [],
                "dropped_off": [],
                "moved": False
            }

            elevators.append(elevator)

            return elevator

        # Construct a new mock for every Elevator() invocation.
        mock_elevator_class.side_effect = create_elevator

        # Preserve direction constants used by System.run().
        mock_elevator_class.UP = ElevatorDirection.UP
        mock_elevator_class.DOWN = ElevatorDirection.DOWN

        # Mock scheduler construction.
        scheduler = Mock()

        mock_get_scheduler.return_value = Mock(
            return_value=scheduler
        )

        # Default scheduler behavior: select elevator zero.
        scheduler.select_elevator.side_effect = (
            lambda passenger: elevators[0]
        )

        yield {
            "elevator_class": mock_elevator_class,
            "get_scheduler": mock_get_scheduler,
            "scheduler": scheduler,
            "elevators": elevators,
        }


class ElevatorDirection:
    """
    Direction constants used by mocked elevators.

    These match the constants defined in Elevator.
    """

    IDLE = 0
    UP = 1
    DOWN = -1


@pytest.fixture
def system(mock_dependencies):
    """
    Construct a System with two mocked elevators.

    With 20 floors, the initial elevator positions
    should be floor 0 and floor 19.

    Each test receives an independent System instance.
    """

    return System(
        capacity=4,
        num_floors=20,
        num_elevators=2,
        heuristic="nearest_request_heuristic",
        scheduler="round_robin_scheduler"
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
    Verify that System initializes:
      - The correct configuration.
      - The requested number of elevators.
      - The scheduler.
      - The simulation clock.
      - The one-shot execution flag.
      - The correct initial elevator positions.
    """

    assert system.capacity == 4
    assert system.num_floors == 20
    assert system.num_elevators == 2

    assert len(system.elevators) == 2

    assert system.current_time == 0
    assert system.has_run is False

    # Verify both elevator constructor calls.
    mock_dependencies["elevator_class"].assert_has_calls([
        call(
            0,
            4,
            20,
            "nearest_request_heuristic",
            initial_floor=0
        ),
        call(
            1,
            4,
            20,
            "nearest_request_heuristic",
            initial_floor=19
        )
    ])

    assert mock_dependencies["elevator_class"].call_count == 2

    mock_dependencies["get_scheduler"].assert_called_once_with(
        "round_robin_scheduler"
    )


# --------------------------------------------------------
# Initial elevator floor distribution
# --------------------------------------------------------

@pytest.mark.parametrize(
    "num_floors,num_elevators,expected_floors",
    [
        (20, 1, [0]),
        (20, 2, [0, 19]),
        (20, 3, [0, 9, 19]),
        (20, 4, [0, 6, 12, 19]),
        (20, 5, [0, 4, 9, 14, 19]),
        (52, 4, [0, 17, 34, 51]),
        (1, 3, [0, 0, 0]),
        (3, 5, [0, 0, 1, 1, 2]),
    ]
)
def test_initial_elevator_floor_distribution(
    mock_dependencies,
    num_floors,
    num_elevators,
    expected_floors
):
    """
    Verify that System distributes elevators evenly
    across the available floors.

    The initial floor calculation is:

        i * (num_floors - 1) // (num_elevators - 1)

    when num_elevators > 1.

    Special cases:
      - A single elevator starts at floor zero.
      - A single-floor building places all elevators at zero.
      - More elevators than floors may share starting floors.
      - Integer division rounds down intermediate positions.

    This test covers both branches of the initial_floor
    conditional expression.
    """

    system = System(
        capacity=4,
        num_floors=num_floors,
        num_elevators=num_elevators,
        heuristic="nearest_request_heuristic",
        scheduler="round_robin_scheduler"
    )

    # Extract the initial positions of the mocked elevators.
    actual_floors = [
        elevator.current_floor
        for elevator in system.elevators
    ]

    assert actual_floors == expected_floors

    # Verify that the correct number of elevators was created.
    assert len(system.elevators) == num_elevators

    assert (
        mock_dependencies["elevator_class"].call_count
        == num_elevators
    )

    # Verify every Elevator constructor received the
    # expected initial_floor keyword argument.
    for i, expected_floor in enumerate(expected_floors):

        mock_dependencies["elevator_class"].assert_any_call(
            i,
            4,
            num_floors,
            "nearest_request_heuristic",
            initial_floor=expected_floor
        )


# --------------------------------------------------------
# Invalid system configuration
# --------------------------------------------------------

@pytest.mark.parametrize(
    "capacity,num_floors,num_elevators",
    [
        (0, 20, 2),
        (-1, 20, 2),
        (4, 0, 2),
        (4, -1, 2),
        (4, 20, 0),
        (4, 20, -1),
    ]
)
def test_invalid_configuration(
    mock_dependencies,
    capacity,
    num_floors,
    num_elevators
):
    """
    Verify that invalid system configurations are rejected.

    Invalid configurations include:
      - Zero or negative elevator capacity.
      - Zero or negative number of floors.
      - Zero or negative number of elevators.

    No elevators should be constructed when validation fails.
    """

    with pytest.raises(ValueError):
        System(
            capacity=capacity,
            num_floors=num_floors,
            num_elevators=num_elevators,
            heuristic="nearest_request_heuristic",
            scheduler="round_robin_scheduler"
        )

    mock_dependencies["elevator_class"].assert_not_called()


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
            capacity=4,
            num_floors=20,
            num_elevators=2,
            heuristic="nearest_request_heuristic",
            scheduler="invalid_scheduler"
        )

    # Scheduler validation happens before elevator creation.
    mock_dependencies["elevator_class"].assert_not_called()


def test_scheduler_receives_elevators(system, mock_dependencies):
    """
    Verify that the scheduler is constructed with the
    elevator objects created by System.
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

def test_assign_elevator(system, mock_dependencies, passenger):
    """
    Verify that System:
      1. Calls the scheduler to select an elevator.
      2. Registers the passenger with that elevator.
      3. Returns the selected elevator.
    """

    selected = system.elevators[0]

    result = system.assign_elevator(passenger)

    mock_dependencies["scheduler"].select_elevator.assert_called_once_with(
        passenger
    )

    selected.add_waiting_passenger.assert_called_once_with(
        passenger
    )

    assert result is selected


def test_assign_second_elevator(system, mock_dependencies, passenger):
    """
    Verify that System uses the elevator selected by
    the scheduler rather than always selecting elevator zero.
    """

    selected = system.elevators[1]

    mock_dependencies["scheduler"].select_elevator.side_effect = None
    mock_dependencies["scheduler"].select_elevator.return_value = selected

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

    system.elevators = [
        "Elevator 0",
        "Elevator 1"
    ]

    assert str(system) == "Elevator 0\nElevator 1"
