"""Compute (MAC) energy and timing model."""
from typing import Tuple


def compute_mac_operation(
    dim: int,
    candidate_vectors: int,
    config,
    compute_energy_pj_per_mac: float = 0.2
) -> Tuple[float, float]:
    """
    Compute MAC operation time and energy.
    
    Returns (time_ns, energy_j)
    """
    tiles_config = config.arch.tiles
    
    # Total MACs
    total_macs = dim * candidate_vectors
    
    # Time based on throughput
    clock_hz = tiles_config.clock_ghz * 1e9
    macs_per_cycle = tiles_config.macs_per_cycle
    macs_per_second = macs_per_cycle * clock_hz
    
    time_s = total_macs / macs_per_second
    time_ns = time_s * 1e9
    
    # Energy
    energy_j = total_macs * compute_energy_pj_per_mac * 1e-12
    
    return time_ns, energy_j

