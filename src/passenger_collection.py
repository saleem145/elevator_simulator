
from collections import defaultdict, deque


class PassengerCollection:
    """
    Manages a collection of passengers grouped by floor.

    Each floor maps to a FIFO (First-In, First-Out) queue
    of passengers.

    The collection can represent either:
      - Waiting passengers, indexed by pickup floor.
      - Onboard passengers, indexed by destination floor.

    A floor is removed from the collection when its queue
    becomes empty.

    The class provides operations for:
      - Adding and removing passengers.
      - Retrieving passengers at a particular floor.
      - Finding floors containing passengers.
      - Finding the next occupied floor in either direction.
      - Counting passengers.
    """

    def __init__(self):
        """
        Initialize an empty collection.

        defaultdict(deque) automatically creates an empty
        deque when a passenger is added to a new floor.
        """

        self._passengers = defaultdict(deque)

    # --------------------------------------------------------
    # Adding passengers
    # --------------------------------------------------------

    def add(self, floor, passenger):
        """
        Add a passenger to the queue associated with a floor.

        Passengers are appended to the end of the queue,
        preserving FIFO ordering.
        """

        self._passengers[floor].append(passenger)

    # --------------------------------------------------------
    # Removing passengers
    # --------------------------------------------------------

    def pop_next(self, floor):
        """
        Remove and return the first passenger at a floor.

        Returns:
            The next passenger in FIFO order, or None
            if no passengers are present at the floor.

        The floor entry is removed when its queue becomes empty.
        """

        queue = self._passengers.get(floor)

        if not queue:
            return None

        # Remove the passenger at the front of the queue.
        passenger = queue.popleft()

        # Remove empty floor entries to keep the collection clean.
        if not queue:
            del self._passengers[floor]

        return passenger

    def pop_k(self, floor, k):
        """
        Remove and return up to k passengers from a floor.

        Passengers are removed in FIFO order.

        Args:
            floor: Floor from which passengers are removed.
            k: Maximum number of passengers to remove.

        Returns:
            A deque containing the removed passengers.

        If k <= 0 or the floor has no passengers,
        an empty deque is returned.

        This method is useful when boarding passengers
        subject to an elevator's available capacity.
        """

        if k <= 0:
            return deque()

        queue = self._passengers.get(floor)

        if not queue:
            return deque()

        # Never remove more passengers than are available.
        count = min(k, len(queue))

        # Remove passengers from the front of the queue.
        passengers = deque(
            queue.popleft()
            for _ in range(count)
        )

        # Remove the floor entry if no passengers remain.
        if not queue:
            del self._passengers[floor]

        return passengers

    def pop_all(self, floor):
        """
        Remove and return all passengers at a floor.

        Returns:
            The deque of passengers previously associated
            with the floor, or an empty deque if none exist.

        This is useful for dropping off all onboard passengers
        whose destination is the current elevator floor.
        """

        return self._passengers.pop(floor, deque())

    # --------------------------------------------------------
    # Retrieving passengers
    # --------------------------------------------------------

    def get(self, floor):
        """
        Return the passenger queue associated with a floor
        without removing it from the collection.

        Returns:
            The deque of passengers at the specified floor,
            or an empty deque if the floor is absent.

        Note:
            For an existing floor, the returned deque is the
            actual internal queue, not a copy. Modifying it
            will modify the collection.
        """

        return self._passengers.get(floor, deque())

    # --------------------------------------------------------
    # Floor queries
    # --------------------------------------------------------

    def floors(self):
        """
        Return a sorted list of floors containing passengers.

        Floors are returned in ascending order.
        """

        return sorted(self._passengers.keys())

    def min_floor(self):
        """
        Return the lowest floor containing passengers.

        Returns None if the collection is empty.
        """

        return min(
            self._passengers,
            default=None
        )

    def max_floor(self):
        """
        Return the highest floor containing passengers.

        Returns None if the collection is empty.
        """

        return max(
            self._passengers,
            default=None
        )

    def next_floor_up(self, current_floor):
        """
        Find the nearest floor above the current floor
        that contains passengers.

        Only floors strictly greater than current_floor
        are considered.

        Returns:
            The nearest higher floor, or None if no such
            floor exists.

        Used by elevator direction heuristics to determine
        whether requests exist ahead in the upward direction.
        """

        return min(
            (
                floor
                for floor in self._passengers
                if floor > current_floor
            ),
            default=None
        )

    def next_floor_down(self, current_floor):
        """
        Find the nearest floor below the current floor
        that contains passengers.

        Only floors strictly less than current_floor
        are considered.

        Returns:
            The nearest lower floor, or None if no such
            floor exists.

        Used by elevator direction heuristics to determine
        whether requests exist ahead in the downward direction.
        """

        return max(
            (
                floor
                for floor in self._passengers
                if floor < current_floor
            ),
            default=None
        )

    # --------------------------------------------------------
    # Passenger counts
    # --------------------------------------------------------

    def count(self, floor=None):
        """
        Count passengers in the collection.

        Args:
            floor: Optional floor to count.
                   If None, count passengers across all floors.

        Returns:
            Number of passengers matching the floor filter.
        """

        if floor is not None:
            return len(
                self._passengers.get(floor, ())
            )

        # Sum passenger counts across all floor queues.
        return sum(
            len(queue)
            for queue in self._passengers.values()
        )

    # --------------------------------------------------------
    # Collection status
    # --------------------------------------------------------

    def is_empty(self):
        """
        Return True if the collection contains no floor entries.

        Empty queues are normally removed by the pop methods,
        so an empty dictionary indicates no passengers remain.
        """

        return not self._passengers

    # --------------------------------------------------------
    # Python special methods
    # --------------------------------------------------------

    def __len__(self):
        """
        Allow len(collection) to return the total number
        of passengers across all floors.
        """

        return self.count()

    def __bool__(self):
        """
        Allow the collection to be used in boolean expressions.

        A collection evaluates to True when it contains
        passengers and False when it is empty.

        Example:
            if collection:
                print("Passengers are present")
        """

        return not self.is_empty()
