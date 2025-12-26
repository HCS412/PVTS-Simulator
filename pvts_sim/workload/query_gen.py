"""Query generation using Poisson process."""
from random import Random
from typing import List


def generate_arrivals(qps: int, duration_s: float, rng: Random) -> List[int]:
    """
    Generate query arrival times using Poisson process.
    
    Returns list of arrival times in nanoseconds.
    """
    # Expected number of queries
    expected_queries = int(qps * duration_s)
    
    # Generate inter-arrival times (exponential distribution)
    # Mean inter-arrival time in seconds
    mean_inter_arrival_s = 1.0 / qps
    
    arrivals_ns = []
    current_time_s = 0.0
    
    for _ in range(expected_queries):
        # Exponential inter-arrival time
        inter_arrival_s = rng.expovariate(qps)
        current_time_s += inter_arrival_s
        
        if current_time_s > duration_s:
            break
        
        arrivals_ns.append(int(current_time_s * 1e9))
    
    return arrivals_ns

