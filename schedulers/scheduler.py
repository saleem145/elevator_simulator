from .round_robin_scheduler import RoundRobinScheduler

def get_scheduler(scheduler):

    if scheduler == "round_robin_scheduler":
        return RoundRobinScheduler

    return None