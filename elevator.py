from passenger_collection import PassengerCollection

class Elevator:

    IDLE = 0
    UP = 1
    DOWN = -1

    def __init__(self, 
                 elevator_id, 
                 capacity, 
                 num_floors, 
                 initial_floor=0):

        if capacity <= 0:
            raise ValueError("Capacity must be positive")

        if num_floors <= 0:
            raise ValueError("Number of floors must be positive")

        if not 0 <= initial_floor < num_floors:
            raise ValueError("Invalid initial floor")

        self.id = elevator_id
        self.capacity = capacity
        self.num_floors = num_floors

        self.current_floor = initial_floor
        self.direction = self.IDLE

        # Waiting passengers indexed by pickup floor
        self.waiting_up = PassengerCollection()
        self.waiting_down = PassengerCollection()

        # Travelling passengers indexed by destination floor
        self.travelling_up = PassengerCollection()
        self.travelling_down = PassengerCollection()

    # --------------------------------------------------------
    # Passenger counts
    # --------------------------------------------------------

    def waiting_passenger_count(self, floor=None, direction=None):
    """
        Count waiting passengers.

        floor: pickup floor (optional)
        direction: UP or DOWN (optional)
    """

        if direction == self.UP:
            return self.waiting_up.count(floor)

        if direction == self.DOWN:
            return self.waiting_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError("Invalid direction")

        return ( self.waiting_up.count(floor) + 
                self.waiting_down.count(floor) )

    def travelling_passenger_count(self, floor=None, direction=None):
    """
        Count onboard passengers.

        floor: destination floor (optional)
        direction: UP or DOWN (optional)
    """

        if direction == self.UP:
            return self.travelling_up.count(floor)

        if direction == self.DOWN:
            return self.travelling_down.count(floor)

        if direction not in (None, self.IDLE):
            raise ValueError("Invalid direction")

        return self.travelling_up.count(floor) + self.travelling_down.count(floor)

    def available_capacity(self):
        return self.capacity - self.travelling_passenger_count()

    # --------------------------------------------------------
    # Passenger assignment
    # --------------------------------------------------------

    def add_waiting_passenger(self, passenger):
        """Add an assigned passenger to the appropriate queue."""
        if not 0 <= passenger.source < self.num_floors:
            raise ValueError("Invalid source floor")

        if not 0 <= passenger.destination < self.num_floors:
            raise ValueError("Invalid destination floor")

        if not passenger.is_waiting:
            raise ValueError("Passenger is not waiting")

        if passenger.direction == self.UP:
            self.waiting_up.add(passenger.source, passenger)
        else:
            self.waiting_down.add(passenger.source, passenger)

    # --------------------------------------------------------
    # Pickup
    # --------------------------------------------------------

    def pickup_passengers(self, floor, current_time):
        """Pick up passengers waiting at floor in current direction."""

        if self.direction == self.IDLE:
            return deque()

        available = self.available_capacity()

        if available <= 0:
            return deque()

        if self.direction == self.UP:
            waiting = self.waiting_up
            travelling = self.travelling_up
        else:
            waiting = self.waiting_down
            travelling = self.travelling_down

        boarded = waiting.pop_k(floor, available)

        for passenger in boarded:
            passenger.board(current_time)
            travelling.add(passenger.destination, passenger)

        return boarded

    # --------------------------------------------------------
    # Dropoff
    # --------------------------------------------------------

    def dropoff_passengers(self, floor, current_time):
        """Drop off all passengers whose destination is floor."""

        dropped_off = deque()
        dropped_off.extend(self.travelling_up.pop_all(floor))
        dropped_off.extend(self.travelling_down.pop_all(floor))

        for passenger in dropped_off:
            passenger.dropoff(current_time)

        return dropped_off

    # --------------------------------------------------------
    # Movement
    # --------------------------------------------------------

    def set_direction(self, direction):

        if direction not in (self.IDLE, self.UP, self.DOWN):
            raise ValueError("Invalid elevator direction")
        self.direction = direction

    def move_one_floor(self):
        """Move one floor in the current direction."""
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
    # Main update
    # --------------------------------------------------------

    def update(self, current_time):
    """
        Perform one simulation time step.

        1. Drop off passengers.
        2. Pick up passengers if capacity allows.
        3. If anyone boarded or got off, remain at this floor.
        4. Otherwise move one floor in current direction.
    """

        floor = self.current_floor

        # First, drop off passengers.
        dropped_off = self.dropoff_passengers(floor, current_time)

        # Then, pick up passengers.
        boarded = self.pickup_passengers(floor, current_time)

        # If passengers boarded or exited, stay at this floor.
        if dropped_off or boarded:
            return { "floor": floor,
                     "dropped_off": dropped_off,
                     "boarded": boarded,
                     "moved": False }

        # Set direction to IDLE if elevator is empty

        # Compute direction if elevator is IDLE


        # Otherwise move one floor.
        moved = self.move_one_floor()

        return {
            "floor": self.current_floor,
            "dropped_off": dropped_off,
            "boarded": boarded,
            "moved": moved
        }

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    def has_waiting_passengers(self):
        return (not self.waiting_up.is_empty() or not self.waiting_down.is_empty())

    def has_onboard_passengers(self):
        return (not self.travelling_up.is_empty() or not self.travelling_down.is_empty())

    def has_pending_passengers(self):
        return self.has_waiting_passengers() or self.has_onboard_passengers()

    # --------------------------------------------------------
    # Print
    # --------------------------------------------------------

    def __str__(self):
        return ( f"Elevator {self.id}: "
                 f"floor={self.current_floor}, "
                 f"direction={self.direction}, "
                 f"passengers={self.passenger_count()}/{self.capacity}" )
