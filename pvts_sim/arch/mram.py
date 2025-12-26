"""MRAM bank model with queueing."""
from typing import List, Tuple


class MRAMBankQueue:
    """Models MRAM banks with conflict queueing."""
    
    def __init__(self, config):
        self.config = config
        self.mram_config = config.arch.memory.mram
        self.num_banks = self.mram_config.banks
        self.bank_next_free: List[int] = [0] * self.num_banks
        self.bank_queue_depth = self.mram_config.bank_queue_depth
        
    def schedule_read(self, bits: int, now_ns: int, bank_id: int = None) -> Tuple[int, float]:
        """
        Schedule a read operation.
        Returns (completion_time_ns, energy_j)
        """
        if bank_id is None:
            # Distribute across banks (simplified)
            bank_id = hash((now_ns, bits)) % self.num_banks
        else:
            bank_id = bank_id % self.num_banks
        
        # Account for ECC overhead
        actual_bits = bits * self.mram_config.ecc_overhead
        
        # Compute operation time and energy
        read_time_ns = self.mram_config.read_latency_ns
        energy_j = actual_bits * self.mram_config.read_energy_pj_per_bit * 1e-12
        
        # Schedule on bank
        start_time = max(now_ns, self.bank_next_free[bank_id])
        done_time = start_time + read_time_ns
        self.bank_next_free[bank_id] = done_time
        
        return int(done_time), energy_j
    
    def schedule_write(self, bits: int, now_ns: int, bank_id: int = None) -> Tuple[int, float]:
        """
        Schedule a write operation.
        Returns (completion_time_ns, energy_j)
        """
        if bank_id is None:
            bank_id = hash((now_ns, bits)) % self.num_banks
        else:
            bank_id = bank_id % self.num_banks
        
        # Account for ECC overhead
        actual_bits = bits * self.mram_config.ecc_overhead
        
        # Compute operation time and energy
        write_time_ns = self.mram_config.write_latency_ns
        energy_j = actual_bits * self.mram_config.write_energy_pj_per_bit * 1e-12
        
        # Schedule on bank
        start_time = max(now_ns, self.bank_next_free[bank_id])
        done_time = start_time + write_time_ns
        self.bank_next_free[bank_id] = done_time
        
        return int(done_time), energy_j

