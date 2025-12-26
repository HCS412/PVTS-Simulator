"""Tile model with MRAM, SRAM, and compute."""
from typing import Tuple

from pvts_sim.types import Query, EnergyBreakdown
from pvts_sim.arch.mram import MRAMBankQueue
from pvts_sim.arch.sram import sram_read_energy, sram_write_energy
from pvts_sim.arch.compute import compute_mac_operation


class Tile:
    """Models a single PVTS tile."""
    
    def __init__(self, tile_id: int, config):
        self.tile_id = tile_id
        self.config = config
        self.mram = MRAMBankQueue(config)
        
    def search(self, query: Query, candidates: int, start_time_ns: int) -> Tuple[int, EnergyBreakdown]:
        """
        Perform search on this tile.
        
        Returns (completion_time_ns, energy_breakdown)
        """
        energy = EnergyBreakdown()
        current_time = start_time_ns
        
        # Compute total bits to read from MRAM
        bits_per_element = 8  # int8
        total_bits = candidates * query.vector_dim * bits_per_element
        
        # Line buffer configuration
        line_buffer_size_bytes = self.config.arch.memory.line_buffer.size_bytes
        line_buffer_size_bits = line_buffer_size_bytes * 8
        
        # Read MRAM in chunks
        num_chunks = max(1, (total_bits + line_buffer_size_bits - 1) // line_buffer_size_bits)
        
        for chunk_idx in range(num_chunks):
            chunk_bits = min(line_buffer_size_bits, total_bits - chunk_idx * line_buffer_size_bits)
            
            # MRAM read
            mram_done_ns, mram_energy = self.mram.schedule_read(
                bits=chunk_bits,
                now_ns=current_time,
                bank_id=chunk_idx
            )
            energy.mram_read_j += mram_energy
            
            # SRAM write (line buffer fill)
            sram_write_e = sram_write_energy(chunk_bits, self.config)
            energy.sram_write_j += sram_write_e
            
            # SRAM read (feeding MAC)
            sram_read_e = sram_read_energy(chunk_bits, self.config)
            energy.sram_read_j += sram_read_e
            
            current_time = mram_done_ns
        
        # Compute time and energy
        compute_time_ns, compute_energy = compute_mac_operation(
            dim=query.vector_dim,
            candidate_vectors=candidates,
            config=self.config,
            compute_energy_pj_per_mac=0.2
        )
        energy.compute_j = compute_energy
        
        # Total time is MRAM reads (overlapped) + compute
        completion_time = current_time + int(compute_time_ns)
        
        return completion_time, energy

