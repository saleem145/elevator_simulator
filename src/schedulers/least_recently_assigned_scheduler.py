from .base_scheduler import BaseScheduler


class LeastRecentlyAssignedScheduler(BaseScheduler):
    """
    Implements least-recently-assigned elevator scheduling.

    Each incoming passenger is assigned to the eligible
    elevator that has gone the longest without receiving
    a passenger assignment.

    Eligibility is determined by System.eligible_elevators(),
    which returns elevators capable of transporting the
    passenger directly from source to destination.

    The scheduler maintains:
      - A monotonically increasing assignment counter.
      - The most recent assignment sequence for each elevator.

    Elevators that have never received an assignment
    are prioritized over previously assigned elevators.

    Ties are resolved using the order of elevators
    returned by System.eligible_elevators().

    The algorithm does not consider:
      - Elevator position.
      - Elevator direction.
      - Elevator occupancy.
      - Passenger waiting time.
      - Estimated pickup time.

    The scheduler only selects an elevator.
    System is responsible for registering the passenger
    with the selected elevator.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self):
        """
        Initialize the least-recently-assigned scheduler.

        Each elevator is initially assigned a sequence
        number of -1, indicating that it has never
        received a passenger assignment.

        The assignment counter starts at zero.
        """

        # Initialize the base scheduler with System.
        super().__init__()

        # Monotonically increasing assignment sequence.
        #
        # Unlike simulation timestamps, this counter
        # distinguishes passenger assignments occurring
        # during the same simulation time step.
        self.assignment_count = 0

        # Track the last assignment sequence for each elevator.
        self.last_assigned = {}

    # --------------------------------------------------------
    # Set system
    # --------------------------------------------------------

    def set_system(self, system):
        """
        Attach System and initialize assignment history.

        Repeated attachment to the same System does not
        reset assignment history.
        """

        if self.system is system and system is not None:
            return

        super().set_system(system)

        self.reset()

    # --------------------------------------------------------
    # Reset the scheduler
    # --------------------------------------------------------

    def reset(self):
        self.assignment_count = 0

        self.last_assigned = {
            elevator.id: -1
            for elevator in self.system.elevators
        }


    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the eligible elevator that was assigned
        a passenger least recently.

        Args:
            passenger:
                Passenger requesting elevator service.

        Returns:
            The eligible Elevator object with the oldest
            assignment sequence number.

        Raises:
            ValueError:
                If no elevator can serve the passenger
                without requiring a transfer.

        Selection procedure:

          1. Retrieve eligible elevators from System.
          2. Find the elevator with the oldest assignment.
          3. Record the new assignment sequence.
          4. Increment the assignment counter.
          5. Return the selected elevator.

        The scheduler does not register the passenger
        with the elevator.
        """

        # ----------------------------------------------------
        # Retrieve eligible elevators
        # ----------------------------------------------------

        # System determines which elevators can serve
        # both the passenger's source and destination.
        eligible = self.system.eligible_elevators(passenger)

        # ----------------------------------------------------
        # Validate eligibility
        # ----------------------------------------------------

        if not eligible:
            raise ValueError(
                "No eligible elevators available"
            )

        # ----------------------------------------------------
        # Select least recently assigned elevator
        # ----------------------------------------------------

        # Select the elevator with the smallest assignment
        # sequence number.
        #
        # Elevators never previously assigned have -1,
        # so they are selected before previously used ones.
        #
        # min() preserves the order of eligible elevators
        # when multiple elevators have equal values.
        elevator = min(
            eligible,
            key=lambda e: self.last_assigned[e.id]
        )

        # ----------------------------------------------------
        # Update assignment history
        # ----------------------------------------------------

        # Record the sequence number of this assignment.
        self.last_assigned[elevator.id] = (
            self.assignment_count
        )

        # Advance the sequence counter for the next request.
        self.assignment_count += 1

        # ----------------------------------------------------
        # Return selected elevator
        # ----------------------------------------------------

        # System.assign_elevator() is responsible for
        # registering the passenger with this elevator.
        return elevator
