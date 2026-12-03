class Passenger:

    def __init__(self, timestamp, id, start_floor, end_floor):

        self.id = id
        self.start_floor = start_floor
        self.end_floor = end_floor
        self.elevator = None
        self.start_time = timestamp
        self.elevator_enter_time = None
        self.elevator_exit_time = None

    def assign_elevator(self, elevator):
        
        self.elevator = elevator

    def enter_elevator(self, timestamp):

        self.elevator_enter_time = timestamp

    def exit_elevator(self, timestamp):

        self.elevator_exit_time = timestamp
