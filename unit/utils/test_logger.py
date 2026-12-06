import pandas as pd
import pytest

from pandas.testing import assert_frame_equal

from src.utils.logger import write_results, print_statistics


# ========================================================
# Fixtures
# ========================================================

@pytest.fixture
def elevator_dfs():
    """
    Create two sample elevator DataFrames.

    Both elevators have three simulation time steps.

    Elevator 0 moves upward:
        0 -> 1 -> 2

    Elevator 1 moves downward:
        5 -> 4 -> 3

    Additional columns are included to verify that
    write_results() exports only time and floor data.
    """

    elevator_0 = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [0, 1, 2],
        "direction": [1, 1, 1],
        "onboard_count": [1, 1, 0],
        "waiting_up_count": [0, 0, 0],
        "waiting_down_count": [0, 0, 0],
        "boarded_count": [1, 0, 0],
        "dropped_off_count": [0, 0, 1],
    })

    elevator_1 = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [5, 4, 3],
        "direction": [-1, -1, -1],
        "onboard_count": [1, 1, 0],
        "waiting_up_count": [0, 0, 0],
        "waiting_down_count": [0, 0, 0],
        "boarded_count": [1, 0, 0],
        "dropped_off_count": [0, 0, 1],
    })

    return [elevator_0, elevator_1]


@pytest.fixture
def passenger_df():
    """
    Create sample passenger data containing three
    completed passenger trips.

    Waiting times:
        2, 4, 6

    Travel times:
        5, 7, 9

    Total times:
        7, 11, 15

    Expected statistics:

        wait_time:
            Minimum = 2
            Maximum = 6
            Average = 4

        travel_time:
            Minimum = 5
            Maximum = 9
            Average = 7

        total_time:
            Minimum = 7
            Maximum = 15
            Average = 11
    """

    return pd.DataFrame({
        "passenger_id": ["P1", "P2", "P3"],
        "elevator_id": [0, 1, 0],
        "request_time": [0, 1, 2],
        "source": [0, 5, 2],
        "destination": [5, 0, 8],
        "pickup_time": [2, 5, 8],
        "dropoff_time": [7, 12, 17],
        "wait_time": [2, 4, 6],
        "travel_time": [5, 7, 9],
        "total_time": [7, 11, 15],
    })


# ========================================================
# write_results(): Directory creation
# ========================================================

def test_write_results_creates_directory(
    tmp_path,
    elevator_dfs
):
    """
    Verify that write_results() creates the parent
    directory when it does not already exist.

    The output argument is now a CSV filename,
    not a directory.
    """

    output_file = tmp_path / "results" / "positions.csv"

    assert not output_file.parent.exists()

    write_results(elevator_dfs, output_file)

    assert output_file.parent.exists()
    assert output_file.parent.is_dir()
    assert output_file.is_file()


def test_write_results_creates_nested_directories(
    tmp_path,
    elevator_dfs
):
    """
    Verify that missing nested parent directories
    are created automatically.

    This exercises Path.mkdir(parents=True).
    """

    output_file = (
        tmp_path
        / "simulation"
        / "run1"
        / "results"
        / "positions.csv"
    )

    write_results(elevator_dfs, output_file)

    assert output_file.is_file()


def test_write_results_existing_directory(
    tmp_path,
    elevator_dfs
):
    """
    Verify that writing into an existing directory
    succeeds without raising an exception.

    This exercises Path.mkdir(exist_ok=True).
    """

    output_dir = tmp_path / "results"
    output_dir.mkdir()

    output_file = output_dir / "positions.csv"

    write_results(elevator_dfs, output_file)

    assert output_file.is_file()


# ========================================================
# write_results(): Single CSV generation
# ========================================================

def test_write_results_creates_single_file(
    tmp_path,
    elevator_dfs
):
    """
    Verify that write_results() creates exactly
    one CSV file for all elevators.

    No individual elevator files or passenger CSV
    files should be generated.
    """

    output_dir = tmp_path / "results"
    output_file = output_dir / "positions.csv"

    write_results(elevator_dfs, output_file)

    files = list(output_dir.glob("*.csv"))

    assert len(files) == 1
    assert files[0] == output_file

    assert not (output_dir / "elevator_0.csv").exists()
    assert not (output_dir / "elevator_1.csv").exists()
    assert not (output_dir / "passengers.csv").exists()


def test_write_results_combined_contents(
    tmp_path,
    elevator_dfs
):
    """
    Verify that the output CSV contains:
      - One time column.
      - One column per elevator.
      - Correct positions for every time step.

    The logger must combine elevator histories
    horizontally rather than writing separate files.
    """

    output_file = tmp_path / "positions.csv"

    write_results(elevator_dfs, output_file)

    actual_df = pd.read_csv(output_file)

    expected_df = pd.DataFrame({
        "time": [0, 1, 2],
        "elevator_0": [0, 1, 2],
        "elevator_1": [5, 4, 3],
    })

    assert_frame_equal(actual_df, expected_df)


def test_write_results_excludes_extra_columns(
    tmp_path,
    elevator_dfs
):
    """
    Verify that elevator state columns other than
    time and floor are not included in the output.

    The assignment requires elevator positions,
    not occupancy, direction, or passenger activity.
    """

    output_file = tmp_path / "positions.csv"

    write_results(elevator_dfs, output_file)

    actual_df = pd.read_csv(output_file)

    assert list(actual_df.columns) == [
        "time",
        "elevator_0",
        "elevator_1",
    ]

    assert "direction" not in actual_df.columns
    assert "onboard_count" not in actual_df.columns
    assert "boarded_count" not in actual_df.columns


def test_write_results_excludes_dataframe_index(
    tmp_path,
    elevator_dfs
):
    """
    Verify that pandas row indices are not exported
    as additional CSV columns.

    write_results() must use index=False.
    """

    output_file = tmp_path / "positions.csv"

    write_results(elevator_dfs, output_file)

    actual_df = pd.read_csv(output_file)

    assert "Unnamed: 0" not in actual_df.columns

    assert list(actual_df.columns) == [
        "time",
        "elevator_0",
        "elevator_1",
    ]


def test_write_results_accepts_string_path(
    tmp_path,
    elevator_dfs
):
    """
    Verify that output_file may be supplied as a string
    rather than a pathlib.Path object.
    """

    output_file = tmp_path / "positions.csv"

    write_results(
        elevator_dfs,
        str(output_file)
    )

    assert output_file.is_file()


def test_write_results_single_elevator(tmp_path):
    """
    Verify that a single elevator produces a CSV
    containing time and elevator_0 only.
    """

    elevator_df = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [3, 4, 5],
    })

    output_file = tmp_path / "positions.csv"

    write_results([elevator_df], output_file)

    actual_df = pd.read_csv(output_file)

    expected_df = pd.DataFrame({
        "time": [0, 1, 2],
        "elevator_0": [3, 4, 5],
    })

    assert_frame_equal(actual_df, expected_df)


def test_write_results_three_elevators(
    tmp_path,
    elevator_dfs
):
    """
    Verify that the logger dynamically creates
    one column per elevator.

    This test extends the two-elevator fixture
    with a third elevator.
    """

    elevator_2 = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [10, 10, 9],
    })

    all_elevators = elevator_dfs + [elevator_2]

    output_file = tmp_path / "positions.csv"

    write_results(all_elevators, output_file)

    actual_df = pd.read_csv(output_file)

    assert list(actual_df.columns) == [
        "time",
        "elevator_0",
        "elevator_1",
        "elevator_2",
    ]

    assert actual_df["elevator_2"].tolist() == [
        10, 10, 9
    ]


# ========================================================
# write_results(): Timestamp validation
# ========================================================

def test_write_results_matching_timestamps(
    tmp_path,
    elevator_dfs
):
    """
    Verify that elevator DataFrames with identical
    timestamps are accepted.

    All elevators must be aligned by simulation time.
    """

    output_file = tmp_path / "positions.csv"

    write_results(elevator_dfs, output_file)

    assert output_file.is_file()


def test_write_results_mismatched_timestamps(tmp_path):
    """
    Verify that mismatched elevator timestamps
    cause ValueError.

    Combining histories with different timestamps
    would produce incorrect elevator positions.
    """

    elevator_0 = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [0, 1, 2],
    })

    elevator_1 = pd.DataFrame({
        "time": [0, 2, 3],
        "floor": [5, 4, 3],
    })

    output_file = tmp_path / "positions.csv"

    with pytest.raises(
        ValueError,
        match="matching simulation timestamps"
    ):
        write_results(
            [elevator_0, elevator_1],
            output_file
        )

    assert not output_file.exists()


def test_write_results_different_lengths(tmp_path):
    """
    Verify that elevator histories with different
    numbers of time steps are rejected.

    Every output row must contain the positions
    of all elevators at the same timestamp.
    """

    elevator_0 = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [0, 1, 2],
    })

    elevator_1 = pd.DataFrame({
        "time": [0, 1],
        "floor": [5, 4],
    })

    with pytest.raises(
        ValueError,
        match="matching simulation timestamps"
    ):
        write_results(
            [elevator_0, elevator_1],
            tmp_path / "positions.csv"
        )


def test_write_results_nondefault_dataframe_indices(
    tmp_path,
    elevator_dfs
):
    """
    Verify that the logger combines DataFrames
    by row position rather than pandas index labels.

    Different original DataFrame indices should
    not affect the combined output.
    """

    elevator_dfs[0].index = [10, 20, 30]
    elevator_dfs[1].index = [100, 200, 300]

    output_file = tmp_path / "positions.csv"

    write_results(elevator_dfs, output_file)

    actual_df = pd.read_csv(output_file)

    expected_df = pd.DataFrame({
        "time": [0, 1, 2],
        "elevator_0": [0, 1, 2],
        "elevator_1": [5, 4, 3],
    })

    assert_frame_equal(actual_df, expected_df)


# ========================================================
# write_results(): Input validation
# ========================================================

def test_write_results_no_elevators(tmp_path):
    """
    Verify that the logger rejects an empty elevator
    collection.

    A positions log cannot be generated without
    at least one elevator DataFrame.
    """

    output_file = tmp_path / "positions.csv"

    with pytest.raises(
        ValueError,
        match="At least one elevator DataFrame is required"
    ):
        write_results([], output_file)

    assert not output_file.exists()


@pytest.mark.parametrize(
    "missing_column",
    [
        "time",
        "floor",
    ]
)
def test_write_results_missing_required_columns(
    tmp_path,
    missing_column
):
    """
    Verify that every elevator DataFrame must contain
    both time and floor columns.

    This covers missing timestamps and missing positions.
    """

    df = pd.DataFrame({
        "time": [0, 1, 2],
        "floor": [0, 1, 2],
    })

    df = df.drop(columns=[missing_column])

    with pytest.raises(
        ValueError,
        match="time and floor columns"
    ):
        write_results(
            [df],
            tmp_path / "positions.csv"
        )


def test_write_results_missing_column_second_elevator(
    tmp_path,
    elevator_dfs
):
    """
    Verify that required-column validation applies
    to every elevator, not just the first one.
    """

    elevator_dfs[1] = elevator_dfs[1].drop(
        columns=["floor"]
    )

    with pytest.raises(
        ValueError,
        match="time and floor columns"
    ):
        write_results(
            elevator_dfs,
            tmp_path / "positions.csv"
        )


# ========================================================
# write_results(): Edge cases
# ========================================================

def test_write_results_empty_histories(tmp_path):
    """
    Verify that empty elevator histories with valid
    columns produce a CSV containing only headers.

    Both elevator DataFrames have matching empty
    timestamp sequences.
    """

    elevator_0 = pd.DataFrame({
        "time": pd.Series(dtype=int),
        "floor": pd.Series(dtype=int),
    })

    elevator_1 = pd.DataFrame({
        "time": pd.Series(dtype=int),
        "floor": pd.Series(dtype=int),
    })

    output_file = tmp_path / "positions.csv"

    write_results(
        [elevator_0, elevator_1],
        output_file
    )

    actual_df = pd.read_csv(output_file)

    assert actual_df.empty

    assert list(actual_df.columns) == [
        "time",
        "elevator_0",
        "elevator_1",
    ]


def test_write_results_overwrites_existing_file(
    tmp_path,
    elevator_dfs
):
    """
    Verify that calling write_results() again with
    the same filename overwrites the previous CSV.

    This documents the current output behavior.
    """

    output_file = tmp_path / "positions.csv"

    # Write original elevator histories.
    write_results(elevator_dfs, output_file)

    # Modify the first elevator's positions.
    modified_dfs = [
        df.copy(deep=True)
        for df in elevator_dfs
    ]

    modified_dfs[0]["floor"] = [9, 8, 7]

    # Write again to the same file.
    write_results(modified_dfs, output_file)

    actual_df = pd.read_csv(output_file)

    assert actual_df["elevator_0"].tolist() == [
        9, 8, 7
    ]

    assert actual_df["elevator_1"].tolist() == [
        5, 4, 3
    ]


def test_write_results_does_not_modify_dataframes(
    tmp_path,
    elevator_dfs
):
    """
    Verify that writing results does not modify
    any original elevator DataFrame.

    The logger should only read the supplied data.
    """

    copies = [
        df.copy(deep=True)
        for df in elevator_dfs
    ]

    write_results(
        elevator_dfs,
        tmp_path / "positions.csv"
    )

    for actual, expected in zip(
        elevator_dfs,
        copies
    ):
        assert_frame_equal(actual, expected)


# ========================================================
# print_statistics(): Passenger counts
# ========================================================

def test_print_statistics_passenger_counts(
    passenger_df,
    capsys
):
    """
    Verify that statistics include:
      - Total number of passengers.
      - Number of completed passenger trips.

    All three sample passengers have dropoff timestamps.
    """

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "Total passengers: 3" in output
    assert "Completed passengers: 3" in output


def test_print_statistics_no_simulation_duration(
    passenger_df,
    capsys
):
    """
    Verify that simulation duration is no longer
    included in the statistics output.

    The assignment does not require this statistic,
    and print_statistics() no longer receives
    elevator DataFrames.
    """

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "Simulation time:" not in output


# ========================================================
# print_statistics(): Waiting time
# ========================================================

def test_print_statistics_wait_time(
    passenger_df,
    capsys
):
    """
    Verify waiting-time statistics.

    Sample waiting times:
        2, 4, 6

    Expected:
        Minimum = 2
        Maximum = 6
        Average = 4
    """

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "wait_time:" in output
    assert "Minimum: 2" in output
    assert "Maximum: 6" in output
    assert "Average: 4.0" in output


# ========================================================
# print_statistics(): Travel time
# ========================================================

def test_print_statistics_travel_time(
    passenger_df,
    capsys
):
    """
    Verify travel-time statistics.

    Sample travel times:
        5, 7, 9

    Expected:
        Minimum = 5
        Maximum = 9
        Average = 7
    """

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "travel_time:" in output
    assert "Minimum: 5" in output
    assert "Maximum: 9" in output
    assert "Average: 7.0" in output


# ========================================================
# print_statistics(): Total time
# ========================================================

def test_print_statistics_total_time(
    passenger_df,
    capsys
):
    """
    Verify total-time statistics.

    Sample total times:
        7, 11, 15

    Expected:
        Minimum = 7
        Maximum = 15
        Average = 11
    """

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "total_time:" in output
    assert "Minimum: 7" in output
    assert "Maximum: 15" in output
    assert "Average: 11.0" in output


# ========================================================
# print_statistics(): Incomplete passengers
# ========================================================

def test_print_statistics_excludes_incomplete(
    passenger_df,
    capsys
):
    """
    Verify that incomplete passenger trips are excluded
    from timing statistics.

    Add a fourth passenger without a dropoff timestamp.

    Expected:
      - Total passengers = 4
      - Completed passengers = 3

    The averages must remain unchanged.
    """

    incomplete = pd.DataFrame([{
        "passenger_id": "P4",
        "elevator_id": 0,
        "request_time": 10,
        "source": 0,
        "destination": 5,
        "pickup_time": None,
        "dropoff_time": None,
        "wait_time": None,
        "travel_time": None,
        "total_time": None,
    }])

    combined_df = pd.concat(
        [passenger_df, incomplete],
        ignore_index=True
    )

    print_statistics(combined_df)

    output = capsys.readouterr().out

    assert "Total passengers: 4" in output
    assert "Completed passengers: 3" in output

    # Incomplete trips must not affect averages.
    assert "Average: 4.0" in output
    assert "Average: 7.0" in output
    assert "Average: 11.0" in output


# ========================================================
# print_statistics(): Empty passenger data
# ========================================================

def test_print_statistics_empty_passengers(capsys):
    """
    Verify that an empty passenger DataFrame produces
    zero passenger counts and None timing statistics.

    Required timing columns must still be present.
    """

    passenger_df = pd.DataFrame(
        columns=[
            "dropoff_time",
            "wait_time",
            "travel_time",
            "total_time",
        ]
    )

    print_statistics(passenger_df)

    output = capsys.readouterr().out

    assert "Total passengers: 0" in output
    assert "Completed passengers: 0" in output

    assert output.count("Minimum: None") == 3
    assert output.count("Maximum: None") == 3
    assert output.count("Average: None") == 3


# ========================================================
# print_statistics(): Missing timing values
# ========================================================

def test_print_statistics_missing_timing_values(
    passenger_df,
    capsys
):
    """
    Verify that missing timing values are excluded
    from the corresponding calculations.

    A completed passenger may have a missing timing
    value in externally supplied data.

    The reporting function uses dropna() to ignore it.
    """

    modified_df = passenger_df.copy(deep=True)

    # Remove the first waiting-time value.
    modified_df.loc[0, "wait_time"] = None

    print_statistics(modified_df)

    output = capsys.readouterr().out

    # Remaining waiting times are 4 and 6.
    assert "wait_time:" in output
    assert "Average: 5.0" in output


def test_print_statistics_all_timing_values_missing(
    passenger_df,
    capsys
):
    """
    Verify that a completed passenger can have missing
    timing values without causing an exception.

    All three timing columns are set to missing values.

    The statistics should print None for every metric.
    """

    modified_df = passenger_df.copy(deep=True)

    modified_df["wait_time"] = None
    modified_df["travel_time"] = None
    modified_df["total_time"] = None

    print_statistics(modified_df)

    output = capsys.readouterr().out

    # All passengers still have dropoff timestamps.
    assert "Completed passengers: 3" in output

    assert output.count("Minimum: None") == 3
    assert output.count("Maximum: None") == 3
    assert output.count("Average: None") == 3


# ========================================================
# print_statistics(): DataFrame preservation
# ========================================================

def test_print_statistics_does_not_modify_dataframe(
    passenger_df,
    capsys
):
    """
    Verify that printing statistics does not modify
    the original passenger DataFrame.

    print_statistics() should only inspect the data
    and write summary information to standard output.
    """

    passenger_copy = passenger_df.copy(deep=True)

    print_statistics(passenger_df)

    # Clear captured output.
    capsys.readouterr()

    assert_frame_equal(
        passenger_df,
        passenger_copy
    )
