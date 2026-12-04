
import csv

from src import Passenger


def load_requests(filename):
    """
    Load passenger requests from a CSV file.

    Each row in the CSV file represents a passenger request
    containing:
      - id: Unique passenger identifier.
      - source: Floor where the passenger requests pickup.
      - dest: Destination floor.
      - time: Simulation time when the request occurs.

    Args:
        filename: Path to the CSV file containing requests.

    Returns:
        A list of Passenger objects in the same order
        as they appear in the CSV file.

    Raises:
        FileNotFoundError: If the input file does not exist.
        KeyError: If a required CSV column is missing.
        ValueError: If a floor or time cannot be converted
                    to an integer, or passenger validation fails.
    """

    # Initialize the list of passenger requests.
    passengers = []

    # Open the CSV file for reading.
    #
    # newline="" allows the csv module to handle
    # newline characters correctly.
    with open(filename, newline="") as file:

        # DictReader interprets the first row as column names
        # and returns each subsequent row as a dictionary.
        reader = csv.DictReader(file)

        # Process each passenger request.
        for row in reader:

            # Construct a Passenger object using the
            # values from the CSV row.
            #
            # Floor numbers and request times are converted
            # from strings to integers.
            #
            # Passenger performs its own validation.
            passenger = Passenger(
                passenger_id=row["id"],
                source=int(row["source"]),
                destination=int(row["dest"]),
                request_time=int(row["time"])
            )

            # Add the passenger to the request list.
            passengers.append(passenger)

    # Return all passenger requests.
    #
    # Sorting and scheduling are handled by System.run().
    return passengers
