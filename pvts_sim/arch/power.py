"""Power model including leakage and gating."""


class PowerModel:
    """Models dynamic and leakage power."""
    
    def __init__(self, config):
        self.config = config
        self.power_config = config.arch.power
        
    def compute_leakage(self, duration_s: float, utilization: float) -> float:
        """
        Compute total leakage energy over simulation duration.
        
        Returns energy in Joules.
        """
        # Tile leakage
        num_tiles = self.config.arch.tiles.num_tiles
        tile_leakage_w = self.power_config.tile_leakage_w
        
        if self.power_config.gating.enabled and utilization < 0.3:
            # Reduce leakage when utilization is low (simplified gating)
            gating_factor = 0.1  # Sleep state uses 10% of active leakage
            effective_tile_leakage = tile_leakage_w * gating_factor
        else:
            effective_tile_leakage = tile_leakage_w
        
        total_tile_leakage_j = effective_tile_leakage * num_tiles * duration_s
        
        # NoC idle power
        noc_idle_w = self.power_config.noc_idle_w
        noc_leakage_j = noc_idle_w * duration_s
        
        total_leakage_j = total_tile_leakage_j + noc_leakage_j
        
        return total_leakage_j

