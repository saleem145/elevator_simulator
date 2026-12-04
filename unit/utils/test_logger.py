import pandas as pd
import pytest

from pandas.testing import assert_frame_equal

from src.utils.logger import write_results, print_statistics


# --------------------------------------------------------
# Test fixtures
# --------------------------------------------------------

@pytest.fixture
def elevator_dfs():
    """
    Create sample elevator DataFrames.

    Each DataFrame contains three simulation time steps.

    Two elevators are represented so that tests can
    verify multiple output files and simulation duration.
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
    Create sample passenger data with three completed trips.

    Waiting times:  2, 4, 6
    Travel times:   5, 7, 9
    Total times:    7, 11, 15

    Expected statistics:

        wait_time:
            min = 2
            max = 6
            avg = 4

        travel_time:
            min = 5
            max = 9
            avg = 7

        total_time:
            min = 7
            max = 15
            avg = 11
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


# --------------------------------------------------------
# write_results(): Directory creation
# --------------------------------------------------------

def test_write_results_creates_directory(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that write_results() creates the output
    directory if it does not already exist.
    """

    output_dir = tmp_path / "results"

    assert not output_dir.exists()

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    assert output_dir.exists()
    assert output_dir.is_dir()


def test_write_results_creates_nested_directories(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that write_results() creates missing
    parent directories automatically.

    This tests Path.mkdir(parents=True).
    """

    output_dir = tmp_path / "simulation" / "run1" / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    assert output_dir.exists()
    assert output_dir.is_dir()


def test_write_results_existing_directory(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that writing results into an existing
    directory does not raise an exception.

    This tests Path.mkdir(exist_ok=True).
    """

    output_dir = tmp_path / "results"
    output_dir.mkdir()

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    assert (output_dir / "passengers.csv").exists()


# --------------------------------------------------------
# write_results(): CSV file generation
# --------------------------------------------------------

def test_write_results_creates_elevator_files(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that one CSV file is created for each
    elevator DataFrame.

    Files should be named:
        elevator_0.csv
        elevator_1.csv
        ...
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    assert (output_dir / "elevator_0.csv").exists()
    assert (output_dir / "elevator_1.csv").exists()


def test_write_results_creates_passenger_file(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that all passenger records are written
    to a single passengers.csv file.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    assert (output_dir / "passengers.csv").exists()


def test_write_results_file_count(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that the number of generated CSV files is:

        number_of_elevators + 1

    The additional file contains passenger records.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    files = list(output_dir.glob("*.csv"))

    assert len(files) == len(elevator_dfs) + 1


# --------------------------------------------------------
# write_results(): CSV contents
# --------------------------------------------------------

def test_write_results_elevator_contents(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that elevator CSV files contain the
    same data as their original DataFrames.

    Read the generated files back using pandas
    and compare them to the originals.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    for i, expected_df in enumerate(elevator_dfs):

        filename = output_dir / f"elevator_{i}.csv"

        actual_df = pd.read_csv(filename)

        assert_frame_equal(
            actual_df,
            expected_df,
            check_dtype=False
        )


def test_write_results_passenger_contents(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that passengers.csv contains all
    passenger records and expected values.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    actual_df = pd.read_csv(
        output_dir / "passengers.csv"
    )

    assert_frame_equal(
        actual_df,
        passenger_df,
        check_dtype=False
    )


def test_write_results_excludes_dataframe_index(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that pandas row indices are not written
    as additional CSV columns.

    write_results() uses index=False.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    actual_df = pd.read_csv(
        output_dir / "elevator_0.csv"
    )

    assert "Unnamed: 0" not in actual_df.columns

    assert list(actual_df.columns) == list(
        elevator_dfs[0].columns
    )


# --------------------------------------------------------
# write_results(): Edge cases
# --------------------------------------------------------

def test_write_results_no_elevators(
    tmp_path,
    passenger_df
):
    """
    Verify that write_results() works when no
    elevator DataFrames are supplied.

    Only passengers.csv should be created.
    """

    output_dir = tmp_path / "results"

    write_results(
        [],
        passenger_df,
        output_dir
    )

    assert (output_dir / "passengers.csv").exists()

    assert not (output_dir / "elevator_0.csv").exists()


def test_write_results_empty_passengers(
    tmp_path,
    elevator_dfs
):
    """
    Verify that an empty passenger DataFrame
    with defined columns can be written to CSV.

    The output file should contain column headers
    but no passenger records.
    """

    passenger_df = pd.DataFrame(
        columns=[
            "passenger_id",
            "dropoff_time",
            "wait_time",
            "travel_time",
            "total_time"
        ]
    )

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    actual_df = pd.read_csv(
        output_dir / "passengers.csv"
    )

    assert actual_df.empty
    assert list(actual_df.columns) == list(
        passenger_df.columns
    )


def test_write_results_overwrites_existing_files(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that running write_results() again
    overwrites existing CSV files.

    This documents the current behavior.
    """

    output_dir = tmp_path / "results"

    write_results(
        elevator_dfs,
        passenger_df,
        output_dir
    )

    # Modify the passenger DataFrame.
    modified_df = passenger_df.iloc[:1].copy()

    write_results(
        elevator_dfs,
        modified_df,
        output_dir
    )

    actual_df = pd.read_csv(
        output_dir / "passengers.csv"
    )

    assert len(actual_df) == 1
    assert actual_df.iloc[0]["passenger_id"] == "P1"


def test_write_results_does_not_modify_dataframes(
    tmp_path,
    elevator_dfs,
    passenger_df
):
    """
    Verify that writing results does not modify
    the original DataFrames.
    """

    elevator_copies = [
        df.copy(deep=True)
        for df in elevator_dfs
    ]

    passenger_copy = passenger_df.copy(deep=True)

    write_results(
        elevator_dfs,
        passenger_df,
        tmp_path / "results"
    )

    for actual, expected in zip(
        elevator_dfs,
        elevator_copies
    ):
        assert_frame_equal(actual, expected)

    assert_frame_equal(
        passenger_df,
        passenger_copy
    )


# --------------------------------------------------------
# print_statistics(): Passenger counts
# --------------------------------------------------------

def test_print_statistics_passenger_counts(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify that the statistics output contains
    the total and completed passenger counts.
    """

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "Total passengers: 3" in output
    assert "Completed passengers: 3" in output


# --------------------------------------------------------
# print_statistics(): Simulation duration
# --------------------------------------------------------

def test_print_statistics_simulation_time(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify that simulation duration is calculated
    from the number of elevator DataFrame rows.

    Both sample elevators contain three time steps.
    """

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "Simulation time: 3" in output


def test_print_statistics_different_elevator_lengths(
    passenger_df,
    capsys
):
    """
    Verify that simulation duration uses the
    longest elevator DataFrame.

    Although System normally updates all elevators
    equally, the reporting function supports
    DataFrames with different lengths.
    """

    elevator_dfs = [
        pd.DataFrame({"time": range(3)}),
        pd.DataFrame({"time": range(7)}),
        pd.DataFrame({"time": range(5)})
    ]

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "Simulation time: 7" in output


def test_print_statistics_no_elevators(
    passenger_df,
    capsys
):
    """
    Verify that simulation duration is zero when
    no elevator DataFrames are supplied.
    """

    print_statistics([], passenger_df)

    output = capsys.readouterr().out

    assert "Simulation time: 0" in output


# --------------------------------------------------------
# print_statistics(): Waiting time
# --------------------------------------------------------

def test_print_statistics_wait_time(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify waiting-time statistics.

    Sample waiting times are:
        2, 4, 6

    Expected:
        Minimum = 2
        Maximum = 6
        Average = 4
    """

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "wait_time:" in output
    assert "Minimum: 2" in output
    assert "Maximum: 6" in output
    assert "Average: 4.0" in output


# --------------------------------------------------------
# print_statistics(): Travel time
# --------------------------------------------------------

def test_print_statistics_travel_time(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify travel-time statistics.

    Sample travel times are:
        5, 7, 9

    Expected:
        Minimum = 5
        Maximum = 9
        Average = 7
    """

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "travel_time:" in output
    assert "Minimum: 5" in output
    assert "Maximum: 9" in output
    assert "Average: 7.0" in output


# --------------------------------------------------------
# print_statistics(): Total time
# --------------------------------------------------------

def test_print_statistics_total_time(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify total-time statistics.

    Sample total times are:
        7, 11, 15

    Expected:
        Minimum = 7
        Maximum = 15
        Average = 11
    """

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "total_time:" in output
    assert "Minimum: 7" in output
    assert "Maximum: 15" in output
    assert "Average: 11.0" in output


# --------------------------------------------------------
# print_statistics(): Incomplete passengers
# --------------------------------------------------------

def test_print_statistics_excludes_incomplete(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify that incomplete passengers are excluded
    from timing statistics.

    Add a fourth passenger without a dropoff timestamp.

    The total passenger count should be four,
    but only three trips should be completed.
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

    print_statistics(elevator_dfs, combined_df)

    output = capsys.readouterr().out

    assert "Total passengers: 4" in output
    assert "Completed passengers: 3" in output

    # Timing averages must still use only completed trips.
    assert "Average: 4.0" in output
    assert "Average: 7.0" in output
    assert "Average: 11.0" in output


# --------------------------------------------------------
# print_statistics(): Empty passenger data
# --------------------------------------------------------

def test_print_statistics_empty_passengers(
    elevator_dfs,
    capsys
):
    """
    Verify that an empty passenger DataFrame
    produces zero counts and None timing statistics.

    Required columns must still be present.
    """

    passenger_df = pd.DataFrame(
        columns=[
            "dropoff_time",
            "wait_time",
            "travel_time",
            "total_time"
        ]
    )

    print_statistics(elevator_dfs, passenger_df)

    output = capsys.readouterr().out

    assert "Total passengers: 0" in output
    assert "Completed passengers: 0" in output

    assert output.count("Minimum: None") == 3
    assert output.count("Maximum: None") == 3
    assert output.count("Average: None") == 3


# --------------------------------------------------------
# print_statistics(): Missing timing values
# --------------------------------------------------------

def test_print_statistics_missing_timing_values(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify that missing timing values are excluded
    from the corresponding statistical calculations.

    A completed passenger may have a missing timing
    value in externally supplied data.

    The reporting function uses dropna() to ignore it.
    """

    modified_df = passenger_df.copy()

    # Remove one waiting-time value.
    modified_df.loc[0, "wait_time"] = None

    print_statistics(elevator_dfs, modified_df)

    output = capsys.readouterr().out

    # Remaining waiting times are 4 and 6.
    assert "Average: 5.0" in output


# --------------------------------------------------------
# print_statistics(): DataFrame preservation
# --------------------------------------------------------

def test_print_statistics_does_not_modify_dataframes(
    elevator_dfs,
    passenger_df,
    capsys
):
    """
    Verify that printing statistics does not modify
    the original elevator or passenger DataFrames.
    """

    elevator_copies = [
        df.copy(deep=True)
        for df in elevator_dfs
    ]

    passenger_copy = passenger_df.copy(deep=True)

    print_statistics(elevator_dfs, passenger_df)

    # Clear captured output.
    capsys.readouterr()

    for actual, expected in zip(
        elevator_dfs,
        elevator_copies
    ):
        assert_frame_equal(actual, expected)

    assert_frame_equal(
        passenger_df,
        passenger_copy
    )
