"""Aggregator model for merging topK results."""
import math
from typing import Tuple

from pvts_sim.types import EnergyBreakdown
from pvts_sim.arch.sram import sram_read_energy, sram_write_energy


class Aggregator:
    """Models hierarchical topK merge."""
    
    def __init__(self, config):
        self.config = config
        
    def merge(
        self,
        num_tiles: int,
        local_top_k: int,
        final_top_k: int,
        start_time_ns: int
    ) -> Tuple[int, EnergyBreakdown]:
        """
        Merge local topK results into final topK.
        
        Returns (completion_time_ns, energy_breakdown)
        """
        energy = EnergyBreakdown()
        
        # Simplified merge model:
        # Time proportional to total items * log(final_k)
        # This approximates heap-based merging
        
        total_items = num_tiles * local_top_k
        comparisons = total_items * math.log2(max(final_top_k, 2))
        
        # Approximate time: 1 comparison per ns (very rough)
        merge_time_ns = int(comparisons * 10)  # 10 ns per comparison
        
        # Energy: SRAM reads/writes for merging
        # Each item read once, final results written
        bits_per_item = (32 + 16)  # id + score
        total_bits_read = total_items * bits_per_item
        total_bits_written = final_top_k * bits_per_item
        
        energy.sram_read_j = sram_read_energy(total_bits_read, self.config)
        energy.sram_write_j = sram_write_energy(total_bits_written, self.config)
        
        completion_time = start_time_ns + merge_time_ns
        
        return completion_time, energy

