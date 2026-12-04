import pytest

from src.passenger import Passenger
from src.utils.requests import load_requests


# --------------------------------------------------------
# Valid CSV input
# --------------------------------------------------------

def test_load_single_request(tmp_path):
    """
    Verify that a valid CSV row is converted into
    a Passenger object with the correct attributes.
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        "10,P1,2,8\n"
    )

    passengers = load_requests(filename)

    assert len(passengers) == 1

    passenger = passengers[0]

    assert isinstance(passenger, Passenger)
    assert passenger.id == "P1"
    assert passenger.source == 2
    assert passenger.destination == 8
    assert passenger.request_time == 10

    assert passenger.is_waiting


def test_load_multiple_requests(tmp_path):
    """
    Verify that multiple CSV rows produce
    multiple Passenger objects.
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        "0,P1,0,5\n"
        "2,P2,3,8\n"
        "5,P3,9,1\n"
    )

    passengers = load_requests(filename)

    assert len(passengers) == 3

    assert [p.id for p in passengers] == [
        "P1", "P2", "P3"
    ]


# --------------------------------------------------------
# Empty and missing files
# --------------------------------------------------------

def test_empty_csv(tmp_path):
    """
    Verify that a CSV containing only column headers
    returns an empty passenger list.
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
    )

    passengers = load_requests(filename)

    assert passengers == []


def test_missing_file(tmp_path):
    """
    Verify that attempting to load a nonexistent
    file raises FileNotFoundError.
    """

    filename = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError):
        load_requests(filename)


# --------------------------------------------------------
# Invalid CSV values
# --------------------------------------------------------

@pytest.mark.parametrize(
    "row",
    [
        "0,P1,abc,5",
        "0,P1,2,xyz",
        "invalid,P1,2,5",
    ]
)
def test_invalid_numeric_values(tmp_path, row):
    """
    Verify that noninteger floor or time values
    raise ValueError during conversion.
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        f"{row}\n"
    )

    with pytest.raises(ValueError):
        load_requests(filename)


@pytest.mark.parametrize(
    "row",
    [
        "0,P1,-1,5",
        "0,P1,2,-5",
        "-1,P1,2,5",
        "0,P1,5,5",
    ]
)
def test_invalid_passenger_requests(tmp_path, row):
    """
    Verify that invalid passenger requests are rejected.

    Passenger.__init__() performs the validation.
    The loader propagates the resulting ValueError.
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        f"{row}\n"
    )

    with pytest.raises(ValueError):
        load_requests(filename)


# --------------------------------------------------------
# Missing CSV columns
# --------------------------------------------------------

@pytest.mark.parametrize(
    "missing_column",
    ["time", "id", "source", "dest"]
)
def test_missing_required_column(tmp_path, missing_column):
    """
    Verify that missing required CSV columns
    raise KeyError when a row is processed.
    """

    columns = [
        "time", "id", "source", "dest"
    ]

    columns.remove(missing_column)

    filename = tmp_path / "requests.csv"

    filename.write_text(
        ",".join(columns) + "\n"
        + ",".join("1" for _ in columns) + "\n"
    )

    with pytest.raises(KeyError):
        load_requests(filename)


# --------------------------------------------------------
# Request ordering
# --------------------------------------------------------

def test_preserves_csv_order(tmp_path):
    """
    Verify that load_requests() preserves the order
    of passengers in the input CSV.

    Sorting is the responsibility of System.run().
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        "10,P1,0,5\n"
        "2,P2,1,8\n"
        "7,P3,3,9\n"
    )

    passengers = load_requests(filename)

    assert [p.id for p in passengers] == [
        "P1", "P2", "P3"
    ]

    assert [p.request_time for p in passengers] == [
        10, 2, 7
    ]


# --------------------------------------------------------
# Duplicate passenger IDs
# --------------------------------------------------------

def test_duplicate_passenger_ids(tmp_path):
    """
    Verify that the loader accepts duplicate IDs.

    The loader only converts CSV rows into Passenger
    objects. Duplicate-ID validation is performed
    later by System.run().
    """

    filename = tmp_path / "requests.csv"

    filename.write_text(
        "time,id,source,dest\n"
        "0,P1,0,5\n"
        "1,P1,2,8\n"
    )

    passengers = load_requests(filename)

    assert len(passengers) == 2
    assert passengers[0].id == passengers[1].id
