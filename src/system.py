import pandas as pd

from .elevator import Elevator
from .schedulers import get_scheduler


class System:
    """
    Manages the elevator simulation.

    The system is responsible for:
      - Managing a collection of elevators.
      - Determining which elevators can serve a passenger.
      - Assigning passenger requests using a scheduler.
      - Advancing elevators through discrete time steps.
      - Tracking elevator states and passenger assignments.
      - Producing pandas DataFrames containing results.

    Elevators are constructed outside System and passed
    into the constructor.

    Each elevator may have different:
      - Passenger capacity.
      - Initial floor.
      - Direction-selection heuristic.
      - Served floors.

    System does not maintain its own floor configuration.

    A passenger journey is currently supported only if
    at least one elevator can transport the passenger
    directly from source to destination.

    Transfers between elevators are not supported.

    The scheduler receives a reference to System, allowing
    it to inspect elevators and retrieve eligible elevators
    for each passenger request.

    The simulation is designed to run once per instance.
    """

    # --------------------------------------------------------
    # Elevator output columns
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Passenger output columns
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, elevators, scheduler):
        """
        Initialize the elevator simulation system.

        Args:
            elevators:
                Collection of already instantiated Elevator objects.

                Each elevator defines its own capacity,
                initial floor, direction heuristic,
                and served floors.

            scheduler:
                Name of the elevator scheduling algorithm.

        Raises:
            ValueError:
                If no elevators are supplied, elevator IDs
                are invalid, or the scheduler is unknown.

            TypeError:
                If any supplied object is not an Elevator.
        """

        # ----------------------------------------------------
        # Store and validate elevator collection
        # ----------------------------------------------------

        # Make a shallow copy of the supplied collection.
        #
        # This prevents changes to the caller's list from
        # changing the list stored by System.
        #
        # The Elevator objects themselves are not copied.
        self.elevators = list(elevators)

        # At least one elevator is required.
        if not self.elevators:
            raise ValueError(
                "At least one elevator is required"
            )

        # ----------------------------------------------------
        # Validate elevator objects and identities
        # ----------------------------------------------------

        # Elevator IDs must correspond to their positions
        # in the supplied elevator list.
        #
        # This ensures elevator IDs match the indices
        # of the elevator DataFrames returned by run().
        for i, elevator in enumerate(self.elevators):

            if not isinstance(elevator, Elevator):
                raise TypeError(
                    "All elevators must be Elevator instances"
                )

            if elevator.id != i:
                raise ValueError(
                    "Elevator IDs must match their list indices"
                )

        # Derive the number of elevators from the list.
        self.num_elevators = len(self.elevators)

        # ----------------------------------------------------
        # Resolve scheduler
        # ----------------------------------------------------

        # Convert the scheduler name to its implementation class.
        scheduler_class = get_scheduler(scheduler)

        if scheduler_class is None:
            raise ValueError(
                "Must specify valid scheduler"
            )

        # ----------------------------------------------------
        # Initialize scheduler
        # ----------------------------------------------------

        # The scheduler receives a reference to System
        # rather than the elevator collection.
        #
        # This allows scheduling algorithms to access:
        #
        #   self.system.elevators
        #   self.system.can_serve(passenger)
        #   self.system.eligible_elevators(passenger)
        #
        # System remains responsible for registering
        # passengers with their assigned elevators.
        #
        # The scheduler only selects an eligible elevator.
        self.scheduler = scheduler_class(self)

        # ----------------------------------------------------
        # Initialize simulation state
        # ----------------------------------------------------

        # Current discrete simulation time.
        self.current_time = 0

        # Prevent repeated execution of the same simulation.
        self.has_run = False


    # --------------------------------------------------------
    # System reset
    # --------------------------------------------------------

    def reset(self, requests=None):
        """
        Reset the simulation so it can be run again.

        Restores:
        - System simulation clock.
        - Simulation execution status.
        - Elevator states.
        - Scheduler assignment history.

        Configuration is preserved.
        """

        # Reset requests.
        if not requests is None:
            for passenger in requests:
                passenger.reset()

        # Reset elevators.
        for elevator in self.elevators:
            elevator.reset()

        # Reset scheduler.
        self.scheduler.reset()

        # Reset simulation clock.
        self.current_time = 0

        # Allow another run.
        self.has_run = False

    # --------------------------------------------------------
    # Scheduler access
    # --------------------------------------------------------

    def get_scheduler(self):
        """
        Return the scheduler currently used by the system.

        The scheduler is instantiated during System
        initialization and retains a reference to System.

        This method returns the existing scheduler instance,
        not the scheduler class or a new instance.

        Returns:
            BaseScheduler:
                The scheduler responsible for assigning
                passenger requests to elevators.
        """

        return self.scheduler

    # --------------------------------------------------------
    # Elevator eligibility
    # --------------------------------------------------------

    def can_serve(self, passenger):
        """
        Determine whether the system can transport a
        passenger without requiring an elevator transfer.

        A journey is serviceable if at least one elevator
        serves both the passenger's source and destination.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            True if at least one elevator can serve the
            complete journey directly.
            False otherwise.

        This method stops searching as soon as an
        eligible elevator is found.
        """

        return any(
            elevator.can_serve(passenger)
            for elevator in self.elevators
        )

    def eligible_elevators(self, passenger):
        """
        Return all elevators capable of transporting
        a passenger without requiring a transfer.

        An elevator is eligible only if it serves both
        the passenger's source and destination floors.

        Args:
            passenger:
                Passenger requesting transportation.

        Returns:
            List of eligible Elevator objects.

            Returns an empty list if no elevator can
            serve the complete journey directly.

        This method does not select an elevator.
        Selection remains the scheduler's responsibility.
        """

        return [
            elevator
            for elevator in self.elevators
            if elevator.can_serve(passenger)
        ]

    # --------------------------------------------------------
    # Elevator assignment
    # --------------------------------------------------------

    def assign_elevator(self, passenger):
        """
        Assign a passenger request to an eligible elevator.

        The scheduler selects an elevator according
        to its configured scheduling algorithm.

        The scheduler can retrieve eligible elevators
        through System.eligible_elevators().

        The passenger is then registered with the
        selected elevator.

        Args:
            passenger:
                Passenger requesting elevator service.

        Returns:
            The Elevator object assigned to the passenger.

        Raises:
            ValueError:
                If the scheduler cannot find an eligible
                elevator or the selected elevator cannot
                serve the passenger.
        """

        # Select an elevator using the configured scheduler.
        #
        # The scheduler uses System.eligible_elevators()
        # to determine which elevators can serve the journey.
        elevator = self.scheduler.select_elevator(passenger)

        # Register the passenger with the selected elevator.
        #
        # Elevator.add_waiting_passenger() validates that
        # the source and destination are served.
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
            current_time:
                Expected simulation time.

        Returns:
            List of dictionaries containing elevator IDs
            and update events.

        Raises:
            ValueError:
                If current_time does not match the
                system's simulation clock.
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

          1. Activate requests scheduled for the current time.
          2. Assign each new passenger to an elevator.
          3. Advance every elevator by one time step.
          4. Record the resulting state of each elevator.

        The simulation continues until:
          - All requests have been activated.
          - No elevator has waiting or onboard passengers.

        After completion, the collected simulation data
        is converted into pandas DataFrames.

        Args:
            requests:
                Iterable of Passenger objects.

            max_time:
                Maximum number of simulation time steps.

        Returns:
            A tuple (elevator_dfs, passenger_df), where:

              elevator_dfs:
                  List of DataFrames, one per elevator.

              passenger_df:
                  DataFrame containing passenger requests,
                  elevator assignments, and timing information.

        Raises:
            ValueError:
                If the simulation has already started,
                max_time is invalid, or a passenger
                request is invalid or cannot be served.

            RuntimeError:
                If the simulation exceeds max_time
                or ends with incomplete passengers.
        """

        # ----------------------------------------------------
        # Validate simulation state
        # ----------------------------------------------------

        # Prevent multiple runs on the same System instance.
        if self.has_run or self.current_time != 0:
            raise ValueError(
                "Simulation has already started"
            )

        if max_time <= 0:
            raise ValueError(
                "max_time must be positive"
            )

        # ----------------------------------------------------
        # Sort passenger requests
        # ----------------------------------------------------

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

        # Track passenger IDs to detect duplicates.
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

            if passenger.source == passenger.destination:
                raise ValueError(
                    "Source equals destination"
                )

            if not passenger.is_waiting:
                raise ValueError(
                    "Passenger already boarded"
                )

            # Verify that at least one elevator can serve
            # the complete passenger journey directly.
            #
            # This also rejects journeys requiring a transfer,
            # since transfers are not currently supported.
            if not self.can_serve(passenger):
                raise ValueError(
                    "No elevator can serve this passenger "
                    "without transfer"
                )

        # ----------------------------------------------------
        # Initialize local simulation records
        # ----------------------------------------------------

        # Maintain one list of records per elevator.
        #
        # Records are stored as dictionaries during simulation
        # and converted into DataFrames after completion.
        elevator_logs = [
            [] for _ in range(self.num_elevators)
        ]

        # Map passenger IDs to their assigned elevator IDs.
        passenger_elevators = {}

        # Index of the next request to activate.
        next_request = 0

        # Mark the simulation as started.
        self.has_run = True

        # ----------------------------------------------------
        # Main simulation loop
        # ----------------------------------------------------

        # Continue while unprocessed requests remain
        # or elevators still have pending work.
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

            # Save the current time before update(),
            # since update() increments the system clock.
            current_time = self.current_time

            events = self.update(current_time)

            # ------------------------------------------------
            # Record elevator states
            # ------------------------------------------------

            # Record the state of each elevator after its update.
            #
            # Waiting counts include passengers assigned
            # to the elevator at all pickup floors.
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

        # Every accepted passenger must have completed
        # their journey.
        if not all(p.is_completed for p in requests):  # pragma: no cover
            raise RuntimeError(
                "Simulation ended with incomplete passengers"
            )

        # ----------------------------------------------------
        # Construct elevator DataFrames
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # Reset passengers
        # ----------------------------------------------------

        self.reset(requests)

        # Return results to the calling script.
        #
        # CSV writing, statistics, and visualization
        # remain outside System.
        return elevator_dfs, passenger_df

    # --------------------------------------------------------
    # String representation
    # --------------------------------------------------------

    def __str__(self):
        """
        Return a multi-line description of all elevators.

        Each line contains the elevator's current floor,
        direction, and occupancy.
        """

        return "\n".join(
            str(elevator)
            for elevator in self.elevators
        )
