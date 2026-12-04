from collections import deque
from random import randrange

from .passenger_collection import PassengerCollection
from .direction_heuristics.heuristic import get_heuristic


class Elevator:
    """
    Represents a single elevator in the simulation.

    The elevator maintains:
      - Its current floor and direction of travel.
      - Passengers waiting to be picked up.
      - Passengers currently travelling inside the elevator.
      - A configurable heuristic for selecting its direction.

    Passengers are grouped by travel direction and floor.

    The elevator advances through discrete simulation time steps
    using the update() method.
    """

    # Elevator travel directions.
    IDLE = 0
    UP = 1
    DOWN = -1

    def __init__(
        self,
        elevator_id,
        capacity,
        num_floors,
        heuristic,
        initial_floor=None
    ):
        """
        Initialize an elevator.

        Args:
            elevator_id: Unique identifier for the elevator.
            capacity: Maximum number of onboard passengers.
            num_floors: Total number of floors in the building.
            heuristic: Name of the direction-selection heuristic.
            initial_floor: Starting floor (zero-based).
        """

        # Validate elevator configuration.
        if capacity <= 0:
            raise ValueError("Capacity must be positive")

        if num_floors <= 0:
            raise ValueError("Number of floors must be positive")

        if initial_floor is not None:
            if not 0 <= initial_floor < num_floors:
                raise ValueError("Invalid initial floor")

        self.id = elevator_id
        self.capacity = capacity
        self.num_floors = num_floors

        # All elevators start stationary.
        if initial_floor is None:
            self.current_floor = randrange(num_floors)
        else:
            self.current_floor = initial_floor
        self.direction = self.IDLE

        # Waiting passengers are indexed by their pickup floor.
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

        # Resolve the configured heuristic and create an instance
        # associated with this elevator.
        #
        # The heuristic can inspect the elevator's state to
        # determine its next direction of travel.
        heuristic_class = get_heuristic(heuristic)

        if heuristic_class is None:
            raise ValueError("Must specify valid heuristic")

        self.heuristic = heuristic_class(self)

    # --------------------------------------------------------
    # Passenger counts
    # --------------------------------------------------------

    def waiting_passenger_count(self, floor=None, direction=None):
        """
        Count passengers waiting for this elevator.

        Args:
            floor: Optional pickup floor. None means all floors.
            direction: Optional travel direction (UP or DOWN).
                       None or IDLE counts both directions.

        Returns:
            Number of waiting passengers matching the filters.
        """

        if direction == self.UP:
            return self.waiting_up.count(floor)

        if direction == self.DOWN:
            return self.waiting_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError("Invalid direction")

        return (
            self.waiting_up.count(floor)
            + self.waiting_down.count(floor)
        )

    def travelling_passenger_count(self, floor=None, direction=None):
        """
        Count passengers currently onboard.

        Args:
            floor: Optional destination floor.
                   None means all destination floors.
            direction: Optional passenger travel direction.
                       None or IDLE counts both directions.

        Returns:
            Number of onboard passengers matching the filters.
        """

        if direction == self.UP:
            return self.travelling_up.count(floor)

        if direction == self.DOWN:
            return self.travelling_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError("Invalid direction")

        return (
            self.travelling_up.count(floor)
            + self.travelling_down.count(floor)
        )

    def available_capacity(self):
        """
        Return the number of additional passengers that
        can board the elevator.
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
        collection based on their desired direction of travel.

        Passengers remain in the waiting collection until
        they board the elevator.
        """

        if not 0 <= passenger.source < self.num_floors:
            raise ValueError("Invalid source floor")

        if not 0 <= passenger.destination < self.num_floors:
            raise ValueError("Invalid destination floor")

        if not passenger.is_waiting:
            raise ValueError("Passenger is not waiting")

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
            floor: Current pickup floor.
            current_time: Current simulation time.

        Returns:
            A deque containing the passengers who boarded.
        """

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
        # collections based on the elevator's direction.
        if self.direction == self.UP:
            waiting = self.waiting_up
            travelling = self.travelling_up
        else:
            waiting = self.waiting_down
            travelling = self.travelling_down

        # Remove up to 'available' passengers from the
        # waiting queue at the current floor.
        boarded = waiting.pop_k(floor, available)

        for passenger in boarded:

            # Record the boarding time and update passenger state.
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

        Args:
            floor: Current elevator floor.
            current_time: Current simulation time.

        Returns:
            A deque containing passengers who exited.
        """

        dropped_off = deque()

        # Remove all passengers whose destination is this floor.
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
            raise ValueError("Invalid elevator direction")

        self.direction = direction

    def move_one_floor(self):
        """
        Move the elevator one floor in its current direction.

        Movement is constrained by the building boundaries.

        Returns:
            True if the elevator moved.
            False if it was idle or unable to move.
        """

        if self.direction == self.UP:

            if self.current_floor < self.num_floors - 1:
                self.current_floor += 1
                return True

        elif self.direction == self.DOWN:

            if self.current_floor > 0:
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

        The direction heuristic is consulted only when the
        elevator has no onboard passengers.

        Args:
            current_time: Current simulation time.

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

        # Step 2: Determine direction if the elevator is empty.
        #
        # While passengers are onboard, the elevator retains
        # its existing direction.
        #
        # When empty, the configured heuristic determines
        # whether to move UP, DOWN, or remain IDLE.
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
        # boarded or exited, or if the elevator is idle.
        #
        # Boarding and dropoff therefore consume a time step.
        if dropped_off or boarded or self.direction == self.IDLE:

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
