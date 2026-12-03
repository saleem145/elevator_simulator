from .nearest_request_heuristic import NearestRequestHeuristic

def get_heuristic(heuristic):

    if heuristic == "nearest_request_heuristic":
        return NearestRequestHeuristic

    return None
