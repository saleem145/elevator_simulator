import pandas as pd

from .elevator import Elevator
from .schedulers.base_scheduler import BaseScheduler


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

    The scheduler is constructed outside System and passed
    into the constructor as an instantiated BaseScheduler.

    System attaches itself to the scheduler using
    scheduler.set_system(self).

    This supports schedulers with custom configuration,
    including WeightedCostBasedScheduler.

    The simulation automatically resets its state after
    successful completion, allowing repeated runs with
    different scheduler parameters.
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
                Collection of already instantiated
                Elevator objects.

                Each elevator defines its own:
                  - Passenger capacity.
                  - Initial floor.
                  - Direction-selection heuristic.
                  - Served floors.

            scheduler:
                An instantiated BaseScheduler object.

                The scheduler must be constructed
                independently of System.

                System attaches itself to the scheduler
                using set_system().

        Raises:
            ValueError:
                If no elevators are supplied, elevator IDs
                are invalid, or the scheduler is already
                attached to another System.

            TypeError:
                If an elevator is not an Elevator instance
                or scheduler is not a BaseScheduler instance.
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
        # Validate scheduler
        # ----------------------------------------------------

        # System now accepts an instantiated scheduler
        # rather than a scheduler name.
        #
        # This allows schedulers to be configured before
        # System construction.
        if not isinstance(scheduler, BaseScheduler):
            raise TypeError(
                "Scheduler must be a BaseScheduler instance"
            )

        # ----------------------------------------------------
        # Initialize simulation state
        # ----------------------------------------------------

        # Initialize simulation state before attaching
        # the scheduler.
        #
        # This ensures System.current_time is available
        # to schedulers during set_system().
        self.current_time = 0

        # Prevent overlapping simulation executions.
        self.has_run = False

        # ----------------------------------------------------
        # Attach scheduler to System
        # ----------------------------------------------------

        # Attach System to the scheduler.
        #
        # BaseScheduler.set_system() validates that the
        # scheduler is not attached to another System.
        #
        # Stateful schedulers may override set_system()
        # to initialize their internal assignment state.
        #
        # WeightedCostBasedScheduler propagates the System
        # reference to its component schedulers.
        scheduler.set_system(self)

        # Retain the supplied scheduler instance.
        #
        # No new scheduler object is constructed.
        self.scheduler = scheduler

    # --------------------------------------------------------
    # System reset
    # --------------------------------------------------------

    def reset(self, requests=None):
        """
        Reset the simulation so it can be run again.

        Restores:
          - Passenger lifecycle state, if requests supplied.
          - Elevator states.
          - Scheduler assignment history.
          - Simulation clock.
          - Simulation execution status.

        Configuration is preserved, including:
          - Elevator definitions.
          - Scheduler instance.
          - Scheduler weights and other parameters.
        """

        # ----------------------------------------------------
        # Reset passengers
        # ----------------------------------------------------

        if requests is not None:
            for passenger in requests:
                passenger.reset()

        # ----------------------------------------------------
        # Reset elevators
        # ----------------------------------------------------

        for elevator in self.elevators:
            elevator.reset()

        # ----------------------------------------------------
        # Reset scheduler
        # ----------------------------------------------------

        # Stateful schedulers clear their assignment
        # history.
        #
        # Stateless schedulers perform no action.
        #
        # Weighted schedulers reset their components
        # while preserving configured weights.
        self.scheduler.reset()

        # ----------------------------------------------------
        # Reset simulation clock
        # ----------------------------------------------------

        self.current_time = 0

        # ----------------------------------------------------
        # Reset execution status
        # ----------------------------------------------------

        self.has_run = False

    # --------------------------------------------------------
    # Scheduler access
    # --------------------------------------------------------

    def get_scheduler(self):
        """
        Return the scheduler currently used by the system.

        The scheduler is constructed outside System
        and attached during initialization.

        Returns:
            BaseScheduler:
                The scheduler responsible for assigning
                passenger requests to elevators.

        The existing scheduler instance is returned.
        No new instance is constructed.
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

        # ----------------------------------------------------
        # Select elevator
        # ----------------------------------------------------

        # The scheduler uses System.eligible_elevators()
        # to determine which elevators can serve the journey.
        elevator = self.scheduler.select_elevator(passenger)

        # ----------------------------------------------------
        # Register passenger
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # Validate simulation time
        # ----------------------------------------------------

        if current_time != self.current_time:
            raise ValueError(
                "Unexpected simulation time"
            )

        events = []

        # ----------------------------------------------------
        # Update elevators
        # ----------------------------------------------------

        for elevator in self.elevators:

            event = elevator.update(current_time)

            # Associate the event with the elevator ID.
            events.append({
                "elevator_id": elevator.id,
                **event
            })

        # Advance simulation clock.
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

        # Prevent multiple runs without resetting.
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

        # Python's sort is stable, so requests with identical
        # arrival times retain their original relative order.
        requests = sorted(
            requests,
            key=lambda p: p.request_time
        )

        # ----------------------------------------------------
        # Validate passenger requests
        # ----------------------------------------------------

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
            if not self.can_serve(passenger):
                raise ValueError(
                    "No elevator can serve this passenger "
                    "without transfer"
                )

        # ----------------------------------------------------
        # Initialize simulation records
        # ----------------------------------------------------

        # Maintain one list of records per elevator.
        elevator_logs = [
            [] for _ in range(self.num_elevators)
        ]

        # Map passenger IDs to assigned elevator IDs.
        passenger_elevators = {}

        # Index of next request to activate.
        next_request = 0

        # Mark simulation as started.
        self.has_run = True

        # ----------------------------------------------------
        # Main simulation loop
        # ----------------------------------------------------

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

                # Select an elevator and register passenger.
                elevator = self.assign_elevator(passenger)

                # Record elevator assignment.
                passenger_elevators[passenger.id] = elevator.id

                next_request += 1

            # ------------------------------------------------
            # Advance elevators
            # ------------------------------------------------

            # Save current time before update(),
            # since update() increments the clock.
            current_time = self.current_time

            events = self.update(current_time)

            # ------------------------------------------------
            # Record elevator states
            # ------------------------------------------------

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
        # Reset simulation
        # ----------------------------------------------------

        # Reset passengers, elevators, scheduler,
        # simulation clock, and execution status.
        #
        # This permits repeated runs using the same
        # System and scheduler instances.
        self.reset(requests)

        # Return results to the calling script.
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
