"""SRAM energy model."""


def sram_read_energy(bits: int, config) -> float:
    """Compute SRAM read energy in Joules."""
    pj_per_bit = config.arch.memory.sram.read_energy_pj_per_bit
    return bits * pj_per_bit * 1e-12


def sram_write_energy(bits: int, config) -> float:
    """Compute SRAM write energy in Joules."""
    pj_per_bit = config.arch.memory.sram.write_energy_pj_per_bit
    return bits * pj_per_bit * 1e-12

