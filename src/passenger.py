class Passenger:
    """
    Represents a passenger requesting elevator transportation.

    Each passenger has:
      - A unique identifier.
      - A source floor and destination floor.
      - A request time.
      - A pickup time, recorded when boarding an elevator.
      - A dropoff time, recorded upon reaching the destination.

    A passenger progresses through three states:

        WAITING -> ONBOARD -> COMPLETED

    The current state is determined by the pickup and dropoff
    timestamps rather than maintained as a separate variable.

    Waiting, travel, and total times are calculated dynamically
    from these timestamps.
    """

    # Passenger travel directions.
    UP = 1
    DOWN = -1

    def __init__(
        self,
        passenger_id,
        source,
        destination,
        request_time
    ):
        """
        Initialize a passenger request.

        Args:
            passenger_id: Unique identifier for the passenger.
            source: Floor where the passenger requests pickup.
            destination: Floor where the passenger wants to go.
            request_time: Simulation time when the request occurs.

        Raises:
            ValueError: If source and destination are identical,
                        either floor is negative, or request time
                        is negative.
        """

        # A passenger must travel to a different floor.
        if source == destination:
            raise ValueError(
                "Source and destination cannot be the same"
            )

        # Floors are indexed starting from zero.
        if source < 0 or destination < 0:
            raise ValueError(
                "Floor numbers cannot be negative"
            )

        # Simulation requests cannot occur before time zero.
        if request_time < 0:
            raise ValueError(
                "Request time cannot be negative"
            )

        # Immutable request information by convention.
        self.id = passenger_id
        self.source = source
        self.destination = destination
        self.request_time = request_time

        # Lifecycle timestamps.
        #
        # None indicates that the corresponding event
        # has not yet occurred.
        self.pickup_time = None
        self.dropoff_time = None


    # --------------------------------------------------------
    # Passenger reset
    # --------------------------------------------------------

    def reset(self):
        """
        Reset the passenger to their initial waiting state.

        Preserve:
        - ID.
        - Source.
        - Destination.
        - Request time.
        """

        self.pickup_time = None
        self.dropoff_time = None


    # --------------------------------------------------------
    # Passenger boarding
    # --------------------------------------------------------

    def board(self, current_time):
        """
        Record the time when the passenger boards an elevator.

        A passenger may board only once and cannot board
        before their request was made.

        Args:
            current_time: Current simulation time.

        Raises:
            ValueError: If the passenger has already boarded
                        or the boarding time precedes the
                        request time.
        """

        # Prevent a passenger from boarding more than once.
        if self.pickup_time is not None:
            raise ValueError(
                "Passenger has already boarded"
            )

        # Boarding cannot occur before the request.
        if current_time < self.request_time:
            raise ValueError(
                "Cannot board before request time"
            )

        # Transition from WAITING to ONBOARD.
        self.pickup_time = current_time

    # --------------------------------------------------------
    # Passenger dropoff
    # --------------------------------------------------------

    def dropoff(self, current_time):
        """
        Record the time when the passenger reaches
        their destination.

        A passenger must have boarded before being dropped off.
        A completed passenger cannot be dropped off again.

        Args:
            current_time: Current simulation time.

        Raises:
            ValueError: If the passenger has not boarded,
                        has already completed the trip,
                        or the dropoff time precedes pickup.
        """

        # A passenger cannot exit before boarding.
        if self.pickup_time is None:
            raise ValueError(
                "Passenger has not boarded"
            )

        # Prevent multiple dropoff events.
        if self.dropoff_time is not None:
            raise ValueError(
                "Passenger already dropped off"
            )

        # Dropoff must occur at or after pickup.
        if current_time < self.pickup_time:
            raise ValueError(
                "Invalid dropoff time"
            )

        # Transition from ONBOARD to COMPLETED.
        self.dropoff_time = current_time

    # --------------------------------------------------------
    # Passenger direction
    # --------------------------------------------------------

    @property
    def direction(self):
        """
        Return the passenger's desired travel direction.

        Returns:
            UP if destination is above source.
            DOWN if destination is below source.

        Source and destination cannot be equal, so
        the direction is always UP or DOWN.
        """

        if self.destination > self.source:
            return self.UP
        else:
            return self.DOWN

    # --------------------------------------------------------
    # Passenger timing statistics
    # --------------------------------------------------------

    @property
    def wait_time(self):
        """
        Return the time spent waiting for an elevator.

        Waiting time is measured from the request until
        the passenger boards.

            wait_time = pickup_time - request_time

        Returns None if the passenger has not boarded.
        """

        if self.pickup_time is None:
            return None

        return self.pickup_time - self.request_time

    @property
    def travel_time(self):
        """
        Return the time spent travelling in the elevator.

        Travel time is measured from boarding until dropoff.

            travel_time = dropoff_time - pickup_time

        Returns None if the trip has not been completed.
        """

        if self.dropoff_time is None:
            return None

        return self.dropoff_time - self.pickup_time

    @property
    def total_time(self):
        """
        Return the total time from request to destination.

        Total time includes both waiting and travelling.

            total_time = dropoff_time - request_time

        Equivalently:

            total_time = wait_time + travel_time

        Returns None if the trip has not been completed.
        """

        if self.dropoff_time is None:
            return None

        return self.dropoff_time - self.request_time

    # --------------------------------------------------------
    # Passenger lifecycle status
    # --------------------------------------------------------

    @property
    def is_waiting(self):
        """
        Return True if the passenger has not yet boarded.

        A passenger is waiting when pickup_time is None.
        """

        return self.pickup_time is None

    @property
    def is_onboard(self):
        """
        Return True if the passenger is currently onboard.

        A passenger is onboard when they have boarded
        but have not yet reached their destination.
        """

        return (
            self.pickup_time is not None
            and self.dropoff_time is None
        )

    @property
    def is_completed(self):
        """
        Return True if the passenger has completed their trip.

        Completion is indicated by a recorded dropoff time.
        """

        return self.dropoff_time is not None

    # --------------------------------------------------------
    # String representation
    # --------------------------------------------------------

    def __repr__(self):
        """
        Return a concise representation of the passenger.

        Useful for debugging and inspecting passenger
        collections during simulation.
        """

        return (
            f"Passenger(id={self.id}, "
            f"source={self.source}, "
            f"destination={self.destination})"
        )
