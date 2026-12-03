from collections import defaultdict, deque

class PassengerCollection:

    def __init__(self):
        self._passengers = defaultdict(deque)

    def add(self, floor, passenger):
        """Add a passenger to the queue for a floor."""
        self._passengers[floor].append(passenger)

    def pop_next(self, floor):
        """Remove and return the next passenger at a floor."""

        queue = self._passengers.get(floor)
        if not queue:
            return None

        passenger = queue.popleft()
        if not queue:
            del self._passengers[floor]

        return passenger

    def pop_k(self, floor, k):
        """Remove and return up to k passengers at a floor."""

        if k <= 0:
            return deque()

        queue = self._passengers.get(floor)
        if not queue:
            return deque()

        count = min(k, len(queue))
        passengers = deque(queue.popleft() for _ in range(count))
        if not queue:
            del self._passengers[floor]

        return passengers

    def pop_all(self, floor):
        """Remove and return all passengers at a floor."""
        return self._passengers.pop(floor, deque())

    def get(self, floor):
        """Return passengers at a floor without removing them."""
        return self._passengers.get(floor, deque())

    def floors(self):
        """Return floors containing passengers."""
        return sorted(self._passengers.keys())

    def min_floor(self):
        return min(self._passengers, default=None)

    def max_floor(self):
        return max(self._passengers, default=None)

    def next_floor_up(self, current_floor):
        return min( (floor for floor in self._passengers if floor > current_floor), default=None )

    def next_floor_down(self, current_floor):
        return max( (floor for floor in self._passengers if floor < current_floor), default=None )

    def count(self, floor=None):
        """Count all passengers or passengers at a specific floor."""
        if floor is not None:
            return len(self._passengers.get(floor, ()))

        return sum(len(queue) for queue in self._passengers.values())

    def is_empty(self):
        return not self._passengers

    def __len__(self):
        return self.count()

    def __bool__(self):
        return not self.is_empty()
