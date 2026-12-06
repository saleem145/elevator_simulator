from collections import deque

from .passenger_collection import PassengerCollection
from .direction_heuristics.heuristic import get_heuristic


class Elevator:
    """
    Represents a single elevator in the simulation.

    The elevator maintains:
      - Its current floor and direction of travel.
      - The floors where it is permitted to stop.
      - Passengers waiting to be picked up.
      - Passengers currently travelling inside the elevator.
      - A configurable heuristic for selecting its direction.

    Passengers are grouped by travel direction and floor.

    Each elevator may serve a different collection of floors,
    allowing the simulation to support:
      - All-floor elevators.
      - Zoned elevators.
      - Express elevators.
      - Hybrid elevator configurations.

    The elevator advances through discrete simulation time
    steps using the update() method.
    """

    # Elevator travel directions.
    IDLE = 0
    UP = 1
    DOWN = -1

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(
        self,
        elevator_id,
        capacity,
        served_floors,
        heuristic,
        initial_floor=None
    ):
        """
        Initialize an elevator.

        Args:
            elevator_id:
                Unique identifier for the elevator.

            capacity:
                Maximum number of onboard passengers.

            served_floors:
                Collection of floors where the elevator
                is permitted to pick up and drop off passengers.

            heuristic:
                Name of the direction-selection heuristic.

            initial_floor:
                Optional starting floor.

                If None, the elevator starts at the
                lowest floor in served_floors.

                If specified, it must be a served floor.

        Raises:
            ValueError:
                If capacity is invalid, served_floors is
                empty or contains invalid floor numbers,
                initial_floor is invalid, or the heuristic
                is unknown.
        """

        # ----------------------------------------------------
        # Validate elevator configuration
        # ----------------------------------------------------

        if capacity <= 0:
            raise ValueError(
                "Capacity must be positive"
            )

        # Convert served floors to an immutable set.
        #
        # This prevents accidental modification of the
        # elevator's service configuration.
        served_floors = frozenset(served_floors)

        # Require at least one served floor.
        if not served_floors:
            raise ValueError(
                "Elevator must serve at least one floor"
            )

        # Floors must be nonnegative integers.
        #
        # Use type(floor) is int to exclude boolean values,
        # since bool is a subclass of int in Python.
        if any(
            type(floor) is not int or floor < 0
            for floor in served_floors
        ):
            raise ValueError(
                "Invalid served floor"
            )

        # If no initial floor is specified, initialize
        # the elevator at its lowest served floor.
        if initial_floor is None:
            initial_floor = min(served_floors)

        # An explicitly specified initial floor must
        # belong to the elevator's service area.
        if initial_floor not in served_floors:
            raise ValueError(
                "Invalid initial floor"
            )

        # ----------------------------------------------------
        # Store elevator configuration
        # ----------------------------------------------------

        self.id = elevator_id
        self.capacity = capacity
        self.served_floors = served_floors

        # ----------------------------------------------------
        # Initialize elevator position and direction
        # ----------------------------------------------------

        self.initial_floor = initial_floor
        self.current_floor = initial_floor

        # All elevators initially start stationary.
        self.direction = self.IDLE

        # ----------------------------------------------------
        # Initialize passenger collections
        # ----------------------------------------------------

        # Waiting passengers are indexed by pickup floor.
        #
        # Separate collections are maintained for passengers
        # wishing to travel UP and DOWN.
        self.waiting_up = PassengerCollection()
        self.waiting_down = PassengerCollection()

        # Onboard passengers are indexed by destination floor.
        #
        # These collections distinguish passengers travelling
        # UP from passengers travelling DOWN.
        self.travelling_up = PassengerCollection()
        self.travelling_down = PassengerCollection()

        # ----------------------------------------------------
        # Initialize direction heuristic
        # ----------------------------------------------------

        # Resolve the heuristic name to its implementation class.
        heuristic_class = get_heuristic(heuristic)

        if heuristic_class is None:
            raise ValueError(
                "Must specify valid heuristic"
            )

        # Each elevator owns its own heuristic instance.
        self.heuristic = heuristic_class(self)


    # --------------------------------------------------------
    # Elevator reset
    # --------------------------------------------------------

    def reset(self):
        """
        Restore the elevator to its initial state.

        Preserve:
        - Elevator ID.
        - Capacity.
        - Served floors.
        - Direction heuristic configuration.
        """

        self.current_floor = self.initial_floor
        self.direction = self.IDLE

        self.waiting_up = PassengerCollection()
        self.waiting_down = PassengerCollection()

        self.travelling_up = PassengerCollection()
        self.travelling_down = PassengerCollection()


    # --------------------------------------------------------
    # Floor eligibility
    # --------------------------------------------------------

    def can_serve(self, passenger):
        """
        Determine whether this elevator can transport
        a passenger directly from source to destination.

        Both the pickup and destination floors must
        belong to the elevator's served_floors collection.

        Args:
            passenger:
                Passenger requesting elevator service.

        Returns:
            True if both floors are served.
            False otherwise.
        """

        return (
            passenger.source in self.served_floors
            and passenger.destination in self.served_floors
        )

    # --------------------------------------------------------
    # Passenger counts
    # --------------------------------------------------------

    def waiting_passenger_count(
        self,
        floor=None,
        direction=None
    ):
        """
        Count passengers waiting for this elevator.

        Args:
            floor:
                Optional pickup floor.
                None means all floors.

            direction:
                Optional travel direction (UP or DOWN).
                None or IDLE counts both directions.

        Returns:
            Number of waiting passengers matching the filters.
        """

        if direction == self.UP:
            return self.waiting_up.count(floor)

        if direction == self.DOWN:
            return self.waiting_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError(
                "Invalid direction"
            )

        return (
            self.waiting_up.count(floor)
            + self.waiting_down.count(floor)
        )

    def travelling_passenger_count(
        self,
        floor=None,
        direction=None
    ):
        """
        Count passengers currently onboard.

        Args:
            floor:
                Optional destination floor.
                None means all destination floors.

            direction:
                Optional passenger travel direction.
                None or IDLE counts both directions.

        Returns:
            Number of onboard passengers matching the filters.
        """

        if direction == self.UP:
            return self.travelling_up.count(floor)

        if direction == self.DOWN:
            return self.travelling_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError(
                "Invalid direction"
            )

        return (
            self.travelling_up.count(floor)
            + self.travelling_down.count(floor)
        )

    def available_capacity(self):
        """
        Return the number of additional passengers
        that can board the elevator.
        """

        return (
            self.capacity
            - self.travelling_passenger_count()
        )

    # --------------------------------------------------------
    # Passenger assignment
    # --------------------------------------------------------

    def add_waiting_passenger(self, passenger):
        """
        Register a passenger assigned to this elevator.

        The passenger is placed into the appropriate waiting
        collection based on their desired travel direction.

        Both the source and destination must be served
        by this elevator.

        Passengers remain in the waiting collection until
        they board.
        """

        # Verify that the elevator serves the pickup floor.
        if passenger.source not in self.served_floors:
            raise ValueError(
                "Source floor not served"
            )

        # Verify that the elevator serves the destination.
        if passenger.destination not in self.served_floors:
            raise ValueError(
                "Destination floor not served"
            )

        # Only passengers who have not yet boarded
        # can be registered as waiting passengers.
        if not passenger.is_waiting:
            raise ValueError(
                "Passenger is not waiting"
            )

        # Index the passenger by pickup floor and direction.
        if passenger.direction == self.UP:

            self.waiting_up.add(
                passenger.source,
                passenger
            )

        else:

            self.waiting_down.add(
                passenger.source,
                passenger
            )

    # --------------------------------------------------------
    # Passenger pickup
    # --------------------------------------------------------

    def pickup_passengers(self, floor, current_time):
        """
        Board passengers waiting at the specified floor.

        Only passengers travelling in the elevator's current
        direction are eligible to board.

        The number of passengers boarded is limited by
        the elevator's available capacity.

        Args:
            floor:
                Current pickup floor.

            current_time:
                Current simulation time.

        Returns:
            A deque containing the passengers who boarded.
        """

        # Express elevators cannot pick up passengers
        # at floors outside their service area.
        if floor not in self.served_floors:
            return deque()

        if self.direction == self.IDLE:
            raise ValueError(
                "Only an elevator that is not idle "
                "can pickup passengers"
            )

        available = self.available_capacity()

        # No passengers can board when the elevator is full.
        if available <= 0:
            return deque()

        # Select the appropriate waiting and travelling
        # collections based on elevator direction.
        if self.direction == self.UP:
            waiting = self.waiting_up
            travelling = self.travelling_up
        else:
            waiting = self.waiting_down
            travelling = self.travelling_down

        # Remove up to 'available' passengers from
        # the waiting queue at the current floor.
        boarded = waiting.pop_k(floor, available)

        for passenger in boarded:

            # Record boarding time and update passenger state.
            passenger.board(current_time)

            # Track the passenger by destination floor.
            travelling.add(
                passenger.destination,
                passenger
            )

        return boarded

    # --------------------------------------------------------
    # Passenger dropoff
    # --------------------------------------------------------

    def dropoff_passengers(self, floor, current_time):
        """
        Drop off all onboard passengers whose destination
        is the specified floor.

        Both travelling collections are checked.

        The elevator cannot drop off passengers at floors
        outside its service area.

        Args:
            floor:
                Current elevator floor.

            current_time:
                Current simulation time.

        Returns:
            A deque containing passengers who exited.
        """

        # Express elevators pass through unserved floors
        # without stopping.
        if floor not in self.served_floors:
            return deque()

        dropped_off = deque()

        # Remove passengers whose destination is this floor.
        dropped_off.extend(
            self.travelling_up.pop_all(floor)
        )

        dropped_off.extend(
            self.travelling_down.pop_all(floor)
        )

        # Mark each passenger as having completed their trip.
        for passenger in dropped_off:
            passenger.dropoff(current_time)

        return dropped_off

    # --------------------------------------------------------
    # Elevator movement
    # --------------------------------------------------------

    def set_direction(self, direction):
        """
        Set the elevator's direction of travel.

        Valid directions are IDLE, UP, and DOWN.
        """

        if direction not in (
            self.IDLE,
            self.UP,
            self.DOWN
        ):
            raise ValueError(
                "Invalid elevator direction"
            )

        self.direction = direction

    def move_one_floor(self):
        """
        Move the elevator one physical floor in its
        current direction.

        Movement is constrained by the lowest and
        highest served floors.

        The elevator may pass through floors that are
        not included in served_floors.

        For example, an express elevator serving:
            {0, 35, 36, ..., 51}

        can travel through floors 1-34 without stopping.

        Returns:
            True if the elevator moved.
            False if idle or unable to move.
        """

        if self.direction == self.UP:

            # Move upward until reaching the highest
            # floor in the elevator's service area.
            if self.current_floor < max(self.served_floors):
                self.current_floor += 1
                return True

        elif self.direction == self.DOWN:

            # Move downward until reaching the lowest
            # floor in the elevator's service area.
            if self.current_floor > min(self.served_floors):
                self.current_floor -= 1
                return True

        return False

    # --------------------------------------------------------
    # Main simulation update
    # --------------------------------------------------------

    def update(self, current_time):
        """
        Advance the elevator by one simulation time step.

        Operations occur in the following order:

          1. Drop off passengers at the current floor.
          2. Recompute direction if no passengers remain onboard.
          3. Pick up waiting passengers travelling in the
             current direction, subject to capacity.
          4. Remain stationary if passengers boarded or exited,
             or if the elevator is idle.
          5. Otherwise, move one floor in the current direction.

        The direction heuristic is consulted only when
        the elevator has no onboard passengers.

        Express elevators may pass through unserved floors
        without picking up or dropping off passengers.

        Args:
            current_time:
                Current simulation time.

        Returns:
            Dictionary containing:
                floor: Elevator floor after the update.
                dropped_off: Passengers who exited.
                boarded: Passengers who boarded.
                moved: Whether the elevator moved.
        """

        floor = self.current_floor

        # Step 1: Drop off passengers at the current floor.
        #
        # Dropoffs happen before pickups, allowing capacity
        # freed by exiting passengers to be used immediately.
        dropped_off = self.dropoff_passengers(
            floor,
            current_time
        )

        # Step 2: Determine direction if elevator is empty.
        #
        # While passengers are onboard, the elevator retains
        # its existing direction.
        #
        # When empty, the heuristic determines whether
        # to move UP, DOWN, or remain IDLE.
        if not self.has_onboard_passengers():

            self.set_direction(
                self.heuristic.compute_direction()
            )

        # Step 3: Pick up passengers at the current floor.
        #
        # Pickup is attempted only when the elevator has
        # a non-IDLE direction.
        boarded = deque()

        if self.direction != self.IDLE:

            boarded = self.pickup_passengers(
                floor,
                current_time
            )

        # Step 4: Remain at the current floor if passengers
        # boarded or exited, or if elevator is idle.
        #
        # Boarding and dropoff consume a time step.
        if (
            dropped_off
            or boarded
            or self.direction == self.IDLE
        ):

            return {
                "floor": floor,
                "dropped_off": dropped_off,
                "boarded": boarded,
                "moved": False
            }

        # Step 5: No passenger activity occurred.
        # Move one floor in the current direction.
        moved = self.move_one_floor()

        return {
            "floor": self.current_floor,
            "dropped_off": dropped_off,
            "boarded": boarded,
            "moved": moved
        }

    # --------------------------------------------------------
    # Elevator status
    # --------------------------------------------------------

    def has_waiting_passengers(self):
        """
        Return True if any passengers assigned to this
        elevator are still waiting to be picked up.
        """

        return (
            not self.waiting_up.is_empty()
            or not self.waiting_down.is_empty()
        )

    def has_onboard_passengers(self):
        """
        Return True if any passengers are currently
        travelling inside the elevator.
        """

        return (
            not self.travelling_up.is_empty()
            or not self.travelling_down.is_empty()
        )

    # --------------------------------------------------------
    # String representation
    # --------------------------------------------------------

    def __str__(self):
        """
        Return a human-readable summary of the elevator's
        current floor, direction, and occupancy.
        """

        return (
            f"Elevator {self.id}: "
            f"floor={self.current_floor}, "
            f"direction={self.direction}, "
            f"passengers="
            f"{self.travelling_passenger_count()}/{self.capacity}"
        )
