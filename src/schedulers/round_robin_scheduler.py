from .base_scheduler import BaseScheduler

class RoundRobinScheduler(BaseScheduler):
    """
    Implements eligibility-aware round-robin elevator scheduling.

    Passenger requests are assigned to elevators sequentially
    in a fixed, circular order.

    Only elevators capable of serving the passenger's
    complete journey without a transfer are considered.

    For example, with four elevators:

        Request 1 -> Elevator 0
        Request 2 -> Elevator 1
        Request 3 -> Elevator 2
        Request 4 -> Elevator 3
        Request 5 -> Elevator 0

    If an elevator cannot serve a passenger, it is skipped
    and the scheduler continues to the next elevator.

    The scheduler maintains a single round-robin index
    across all elevators, regardless of eligibility.

    The algorithm does not consider:
      - Elevator position.
      - Elevator direction.
      - Elevator occupancy.
      - Estimated passenger waiting time.

    The scheduler only selects an elevator.
    System is responsible for registering the passenger
    with the selected elevator.
    """

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self, system):
        """
        Initialize the round-robin scheduler.

        Args:
            system:
                System instance managing the elevators.

        The scheduler retains a reference to System,
        allowing it to retrieve eligible elevators
        for each passenger request.

        The round-robin index identifies the elevator
        to consider first for the next assignment.
        """

        # Initialize the base scheduler with System.
        super().__init__(system)

        # Start by considering the first elevator.
        self.next_elevator = 0


    # --------------------------------------------------------
    # Reset the scheduler
    # --------------------------------------------------------

    def reset(self):
        self.next_elevator = 0


    # --------------------------------------------------------
    # Elevator selection
    # --------------------------------------------------------

    def select_elevator(self, passenger):
        """
        Select the next eligible elevator using
        round-robin scheduling.

        Args:
            passenger:
                Passenger requesting elevator service.

        Returns:
            The next eligible Elevator object in the
            round-robin sequence.

        Raises:
            ValueError:
                If no elevator can serve the passenger.

        Selection procedure:

          1. Retrieve eligible elevators from System.
          2. Start searching at next_elevator.
          3. Skip ineligible elevators.
          4. Select the first eligible elevator.
          5. Advance next_elevator to the position
             immediately following the selected elevator.

        The scheduler does not modify passenger queues.
        """

        # ----------------------------------------------------
        # Retrieve eligible elevators
        # ----------------------------------------------------

        # System determines which elevators can transport
        # the passenger directly from source to destination.
        eligible = self.system.eligible_elevators(passenger)

        # No elevator can serve the requested journey.
        if not eligible:
            raise ValueError(
                "No eligible elevators available"
            )

        # ----------------------------------------------------
        # Retrieve elevator collection
        # ----------------------------------------------------

        # Maintain the round-robin rotation across
        # the complete elevator collection, rather than
        # only the eligible subset.
        elevators = self.system.elevators

        num_elevators = len(elevators)

        # ----------------------------------------------------
        # Find next eligible elevator
        # ----------------------------------------------------

        # Search at most one complete rotation.
        #
        # Starting from next_elevator, examine each
        # elevator in circular order until an eligible
        # elevator is found.
        for offset in range(num_elevators):

            # Calculate the candidate index.
            #
            # Modulo wraps around to zero after reaching
            # the end of the elevator collection.
            index = (
                self.next_elevator + offset
            ) % num_elevators

            elevator = elevators[index]

            # Skip elevators that cannot serve this passenger.
            #
            # Use identity comparison to ensure we match
            # the actual Elevator object, rather than relying
            # on custom equality behavior.
            if not any(
                elevator is candidate
                for candidate in eligible
            ):
                continue

            # ------------------------------------------------
            # Update round-robin position
            # ------------------------------------------------

            # The next passenger request starts searching
            # immediately after the selected elevator.
            self.next_elevator = (
                index + 1
            ) % num_elevators

            # Return the selected elevator.
            #
            # System.assign_elevator() is responsible for
            # registering the passenger.
            return elevator

        # ----------------------------------------------------
        # Defensive validation
        # ----------------------------------------------------

        # This should never happen if eligible_elevators()
        # returns a subset of System.elevators.
        raise RuntimeError(
            "Eligible elevator not found"
        )
