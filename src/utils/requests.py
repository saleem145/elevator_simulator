import csv

from src import Passenger

def load_requests(filename):

    passengers = []

    with open(filename, newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            passenger = Passenger(
                passenger_id=row["id"],
                source=int(row["source"]),
                destination=int(row["dest"]),
                request_time=int(row["time"])
            )

            passengers.append(passenger)

    return passengers
