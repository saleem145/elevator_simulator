import pandas as pd

from .elevator import Elevator
from .schedulers import get_scheduler


class System:
    """
    Manages the elevator simulation.

    The system is responsible for:
      - Creating and managing multiple elevators.
      - Assigning passenger requests using a configurable scheduler.
      - Advancing all elevators through discrete time steps.
      - Tracking elevator states and passenger assignments.
      - Producing pandas DataFrames containing simulation results.

    Each elevator uses its own configurable direction heuristic
    to determine its movement when no passengers are onboard.

    The scheduler determines which elevator is assigned to
    each incoming passenger request.

    The simulation is designed to run once per System instance.
    """

    # Columns recorded for each elevator at every simulation
    # time step. Each elevator produces a separate DataFrame.
    ELEVATOR_COLUMNS = [
        "time",
        "floor",
        "direction",
        "onboard_count",
        "waiting_up_count",
        "waiting_down_count",
        "boarded_count",
        "dropped_off_count",
    ]

    # Columns recorded for each passenger after the simulation.
    # All passengers are included in a single DataFrame.
    PASSENGER_COLUMNS = [
        "passenger_id",
        "elevator_id",
        "request_time",
        "source",
        "destination",
        "pickup_time",
        "dropoff_time",
        "wait_time",
        "travel_time",
        "total_time",
    ]

    def __init__(
        self,
        capacity,
        num_floors,
        num_elevators,
        heuristic,
        scheduler
    ):
        """
        Initialize the elevator system.

        Args:
            capacity: Maximum number of passengers per elevator.
            num_floors: Number of floors in the building.
            num_elevators: Number of elevators in the system.
            heuristic: Name of the direction heuristic used
                       by each elevator.
            scheduler: Name of the elevator assignment scheduler.

        Raises:
            ValueError: If the system configuration is invalid
                        or the scheduler is not recognized.
        """

        # Validate the system configuration.
        if num_elevators <= 0:
            raise ValueError(
                "Number of elevators must be positive"
            )

        if capacity <= 0:
            raise ValueError(
                "Capacity must be positive"
            )

        if num_floors <= 0:
            raise ValueError(
                "Number of floors must be positive"
            )

        # Resolve the scheduler name to its implementation class.
        scheduler_class = get_scheduler(scheduler)

        if scheduler_class is None:
            raise ValueError(
                "Must specify valid scheduler"
            )

        # Store system configuration.
        self.capacity = capacity
        self.num_floors = num_floors
        self.num_elevators = num_elevators

        # Create the elevators.
        #
        # Each elevator receives the same heuristic name,
        # but constructs its own heuristic instance.
        #
        # All elevators start at floor zero by default.
        self.elevators = [
            Elevator(
                i,
                capacity,
                num_floors,
                heuristic,
                initial_floor=(
                    i * (num_floors - 1) // (num_elevators - 1)
                    if num_elevators > 1
                    else 0
                )
            )
            for i in range(num_elevators)
        ]

        # Create the scheduler and provide access to all
        # elevators so it can make assignment decisions.
        self.scheduler = scheduler_class(self.elevators)

        # Simulation clock, measured in discrete time steps.
        self.current_time = 0

        # Prevent the same System instance from running
        # more than one simulation.
        self.has_run = False

    # --------------------------------------------------------
    # Elevator assignment
    # --------------------------------------------------------

    def assign_elevator(self, passenger):
        """
        Assign a passenger request to an elevator.

        The scheduler selects the elevator according to its
        assignment algorithm.

        The passenger is then added to that elevator's
        waiting collection.

        Args:
            passenger: Passenger requesting elevator service.

        Returns:
            The Elevator object assigned to the passenger.
        """

        # Select an elevator using the configured scheduler.
        elevator = self.scheduler.select_elevator(passenger)

        # Register the passenger with the selected elevator.
        elevator.add_waiting_passenger(passenger)

        return elevator

    # --------------------------------------------------------
    # Simulation update
    # --------------------------------------------------------

    def update(self, current_time):
        """
        Advance all elevators by one simulation time step.

        Each elevator independently:
          - Drops off passengers at its current floor.
          - Determines its direction when empty.
          - Picks up waiting passengers.
          - Moves one floor if no boarding or dropoff occurs.

        Args:
            current_time: Expected simulation time.

        Returns:
            A list of dictionaries, one per elevator,
            containing the elevator ID and update events.

        Raises:
            ValueError: If current_time does not match
                        the system's simulation clock.
        """

        # Ensure updates occur in chronological order.
        if current_time != self.current_time:
            raise ValueError(
                "Unexpected simulation time"
            )

        events = []

        # Advance every elevator exactly once.
        for elevator in self.elevators:

            event = elevator.update(current_time)

            # Associate the event with the elevator ID.
            events.append({
                "elevator_id": elevator.id,
                **event
            })

        # Advance the simulation clock after all elevators
        # have completed their updates.
        self.current_time += 1

        return events

    # --------------------------------------------------------
    # Simulation status
    # --------------------------------------------------------

    def has_pending_work(self):
        """
        Determine whether any elevator still has work.

        Work is pending if at least one elevator has:
          - Passengers waiting to be picked up.
          - Passengers currently onboard.

        Returns:
            True if any elevator has pending work.
            False otherwise.
        """

        return any(
            elevator.has_waiting_passengers()
            or elevator.has_onboard_passengers()
            for elevator in self.elevators
        )

    # --------------------------------------------------------
    # Simulation runner
    # --------------------------------------------------------

    def run(self, requests, max_time=100000):
        """
        Execute the elevator simulation.

        Passenger requests are processed in chronological order.
        At each simulation time step:

          1. Activate all requests scheduled for the current time.
          2. Assign each new passenger to an elevator.
          3. Advance every elevator by one time step.
          4. Record the resulting state of each elevator.

        The simulation continues until:
          - All requests have been activated.
          - No elevator has waiting or onboard passengers.

        After completion, the collected simulation data is
        converted into pandas DataFrames.

        Args:
            requests: Iterable of Passenger objects.
            max_time: Maximum number of simulation time steps.

        Returns:
            A tuple (elevator_dfs, passenger_df), where:

              elevator_dfs:
                  List of DataFrames, one per elevator.
                  Each row represents one simulation time step.

              passenger_df:
                  DataFrame containing all passenger requests,
                  assignments, and timing information.

        Raises:
            ValueError: If the simulation has already started,
                        max_time is invalid, or a passenger
                        request is invalid.
            RuntimeError: If the simulation exceeds max_time
                          or ends with incomplete passengers.
        """

        # Prevent multiple runs on the same System instance.
        if self.has_run or self.current_time != 0:
            raise ValueError(
                "Simulation has already started"
            )

        if max_time <= 0:
            raise ValueError(
                "max_time must be positive"
            )

        # Sort requests by arrival time.
        #
        # Python's sort is stable, so requests with identical
        # arrival times retain their original relative order.
        requests = sorted(
            requests,
            key=lambda p: p.request_time
        )

        # ----------------------------------------------------
        # Validate passenger requests
        # ----------------------------------------------------

        # Track passenger IDs locally to detect duplicates.
        ids = set()

        for passenger in requests:

            if passenger.id in ids:
                raise ValueError(
                    "Duplicate passenger ID"
                )

            ids.add(passenger.id)

            if passenger.request_time < 0:
                raise ValueError(
                    "Invalid request time"
                )

            if not 0 <= passenger.source < self.num_floors:
                raise ValueError(
                    "Invalid source floor"
                )

            if not 0 <= passenger.destination < self.num_floors:
                raise ValueError(
                    "Invalid destination floor"
                )

            if passenger.source == passenger.destination:
                raise ValueError(
                    "Source equals destination"
                )

            if not passenger.is_waiting:
                raise ValueError(
                    "Passenger already boarded"
                )

        # ----------------------------------------------------
        # Initialize local simulation records
        # ----------------------------------------------------

        # Maintain one list of records per elevator.
        #
        # Records are stored as dictionaries during simulation
        # and converted to DataFrames only after completion.
        #
        # This avoids repeatedly modifying pandas DataFrames
        # inside the simulation loop.
        elevator_logs = [
            [] for _ in range(self.num_elevators)
        ]

        # Map each passenger ID to the elevator assigned
        # by the scheduler.
        #
        # This information is used when constructing
        # the final passenger DataFrame.
        passenger_elevators = {}

        # Index of the next passenger request to activate.
        next_request = 0

        # Mark the simulation as started.
        self.has_run = True

        # ----------------------------------------------------
        # Main simulation loop
        # ----------------------------------------------------

        # Continue while unprocessed requests remain or
        # any elevator still has waiting/onboard passengers.
        while (
            next_request < len(requests)
            or self.has_pending_work()
        ):

            # Prevent simulations from running indefinitely.
            if self.current_time >= max_time:
                raise RuntimeError(
                    "Simulation exceeded maximum time"
                )

            # ------------------------------------------------
            # Activate passenger requests
            # ------------------------------------------------

            # Process all passengers whose request time
            # matches the current simulation time.
            #
            # Multiple requests may arrive simultaneously.
            while (
                next_request < len(requests)
                and requests[next_request].request_time
                    == self.current_time
            ):

                passenger = requests[next_request]

                # Select an elevator and register the passenger.
                elevator = self.assign_elevator(passenger)

                # Record the assignment for final reporting.
                passenger_elevators[passenger.id] = elevator.id

                next_request += 1

            # ------------------------------------------------
            # Advance all elevators
            # ------------------------------------------------

            # Save the current time before update(), since
            # update() increments the system clock.
            current_time = self.current_time

            events = self.update(current_time)

            # ------------------------------------------------
            # Record elevator states
            # ------------------------------------------------

            # Record the state of each elevator after its update.
            #
            # State fields:
            #   floor: Current floor after movement.
            #   direction: Current elevator direction.
            #   onboard_count: Passengers currently onboard.
            #   waiting_up_count: Assigned passengers waiting UP.
            #   waiting_down_count: Assigned passengers waiting DOWN.
            #
            # Event fields:
            #   boarded_count: Passengers boarded this step.
            #   dropped_off_count: Passengers exited this step.
            #
            # Waiting counts include passengers at all floors
            # assigned to the elevator, not just its current floor.
            for i, (elevator, event) in enumerate(
                zip(self.elevators, events)
            ):

                elevator_logs[i].append({
                    "time": current_time,
                    "floor": elevator.current_floor,
                    "direction": elevator.direction,
                    "onboard_count":
                        elevator.travelling_passenger_count(),
                    "waiting_up_count":
                        elevator.waiting_passenger_count(
                            direction=Elevator.UP
                        ),
                    "waiting_down_count":
                        elevator.waiting_passenger_count(
                            direction=Elevator.DOWN
                        ),
                    "boarded_count":
                        len(event["boarded"]),
                    "dropped_off_count":
                        len(event["dropped_off"]),
                })

        # ----------------------------------------------------
        # Verify simulation completion
        # ----------------------------------------------------

        # Every accepted passenger must have reached
        # their destination.
        if not all(p.is_completed for p in requests):
            raise RuntimeError(
                "Simulation ended with incomplete passengers"
            )   # pragma: no cover

        # ----------------------------------------------------
        # Construct elevator DataFrames
        # ----------------------------------------------------

        # Convert each elevator's list of records into
        # a separate pandas DataFrame.
        elevator_dfs = [
            pd.DataFrame(
                log,
                columns=self.ELEVATOR_COLUMNS
            )
            for log in elevator_logs
        ]

        # ----------------------------------------------------
        # Construct passenger DataFrame
        # ----------------------------------------------------

        # Each passenger contributes one record containing:
        #   - Original request information.
        #   - Assigned elevator ID.
        #   - Pickup and dropoff timestamps.
        #   - Waiting, travel, and total times.
        #
        # Timing values are obtained from the Passenger
        # properties after the simulation has completed.
        passenger_records = []

        for passenger in requests:

            passenger_records.append({
                "passenger_id": passenger.id,
                "elevator_id":
                    passenger_elevators[passenger.id],
                "request_time": passenger.request_time,
                "source": passenger.source,
                "destination": passenger.destination,
                "pickup_time": passenger.pickup_time,
                "dropoff_time": passenger.dropoff_time,
                "wait_time": passenger.wait_time,
                "travel_time": passenger.travel_time,
                "total_time": passenger.total_time,
            })

        passenger_df = pd.DataFrame(
            passenger_records,
            columns=self.PASSENGER_COLUMNS
        )

        # Return simulation results to the calling script.
        #
        # CSV writing, statistics, and visualization are
        # handled outside System.
        return elevator_dfs, passenger_df

    # --------------------------------------------------------
    # String representation
    # --------------------------------------------------------

    def __str__(self):
        """
        Return a multi-line description of all elevators.

        Each line contains an elevator's current floor,
        direction, and occupancy.
        """

        return "\n".join(
            str(elevator)
            for elevator in self.elevators
        )
