"""Network-on-Chip (NoC) model."""
import math
from typing import Tuple


class NoC:
    """Models NoC with mesh topology, broadcast, and congestion."""
    
    def __init__(self, config):
        self.config = config
        self.noc_config = config.arch.noc
        self.num_tiles = config.arch.tiles.num_tiles
        
        # Simple congestion tracking (aggregate offered load)
        self.total_bits_sent = 0
        self.simulation_start_ns = 0
        
    def broadcast(self, query_bits: int, now_ns: int) -> Tuple[int, float]:
        """
        Broadcast query to all tiles using tree multicast.
        
        Returns (completion_time_ns, energy_j)
        """
        if self.noc_config.broadcast.model == 'tree_multicast':
            fanout = self.noc_config.broadcast.fanout_factor
            tree_depth = math.ceil(math.log(self.num_tiles, fanout))
            
            # Latency: each level involves hop latency + serialization
            hop_latency_ns = self.noc_config.hop_latency_ns
            
            # Serialization time (simplified: based on link bandwidth)
            link_bw_bps = self.noc_config.link_bw_gbps * 1e9
            serialization_ns = (query_bits / link_bw_bps) * 1e9
            
            latency_per_level = hop_latency_ns + serialization_ns
            total_latency_ns = tree_depth * latency_per_level
            
            # Energy: approximate total bits moved across all links
            # In a tree, each bit traverses log(n) levels on average
            total_bit_hops = query_bits * tree_depth * self.num_tiles / fanout
            
            router_energy = total_bit_hops * self.noc_config.router_energy_pj_per_bit * 1e-12
            link_energy = total_bit_hops * self.noc_config.link_energy_pj_per_bit * 1e-12
            total_energy_j = router_energy + link_energy
            
        else:  # naive broadcast
            # Each tile receives directly
            total_latency_ns = self.noc_config.hop_latency_ns
            total_bit_moves = query_bits * self.num_tiles
            total_energy_j = total_bit_moves * (
                self.noc_config.router_energy_pj_per_bit + 
                self.noc_config.link_energy_pj_per_bit
            ) * 1e-12
        
        # Apply congestion multiplier if enabled
        if self.noc_config.congestion.enabled:
            congestion_factor = self._get_congestion_factor()
            total_latency_ns *= congestion_factor
        
        self.total_bits_sent += query_bits * self.num_tiles
        completion_time = now_ns + int(total_latency_ns)
        
        return completion_time, total_energy_j
    
    def send_result(self, src_tile: int, bits: int, now_ns: int) -> Tuple[int, float]:
        """
        Send result from tile to aggregator.
        
        Returns (completion_time_ns, energy_j)
        """
        # Mesh topology: approximate manhattan distance
        mesh_dim = int(math.sqrt(self.num_tiles))
        src_x, src_y = src_tile % mesh_dim, src_tile // mesh_dim
        # Assume aggregator at center
        agg_x, agg_y = mesh_dim // 2, mesh_dim // 2
        
        hops = abs(src_x - agg_x) + abs(src_y - agg_y)
        
        # Latency
        hop_latency_ns = self.noc_config.hop_latency_ns
        link_bw_bps = self.noc_config.link_bw_gbps * 1e9
        serialization_ns = (bits / link_bw_bps) * 1e9
        
        total_latency_ns = hops * hop_latency_ns + serialization_ns
        
        # Energy
        bit_hops = bits * hops
        energy_j = bit_hops * (
            self.noc_config.router_energy_pj_per_bit +
            self.noc_config.link_energy_pj_per_bit
        ) * 1e-12
        
        # Congestion
        if self.noc_config.congestion.enabled:
            congestion_factor = self._get_congestion_factor()
            total_latency_ns *= congestion_factor
        
        self.total_bits_sent += bits
        completion_time = now_ns + int(total_latency_ns)
        
        return completion_time, energy_j
    
    def reduce_merge(self, partial_lists: int, now_ns: int) -> Tuple[int, float]:
        """
        Hierarchical tree merge (if configured).
        
        Returns (completion_time_ns, energy_j)
        """
        # Simplified: similar to broadcast but in reverse
        cluster_size = self.noc_config.reduction.cluster_size
        tree_depth = math.ceil(math.log(partial_lists, cluster_size))
        
        # Each level merges cluster_size lists
        avg_bits_per_list = 1024  # Approximate
        hop_latency_ns = self.noc_config.hop_latency_ns
        
        total_latency_ns = tree_depth * hop_latency_ns
        total_energy_j = tree_depth * avg_bits_per_list * (
            self.noc_config.router_energy_pj_per_bit +
            self.noc_config.link_energy_pj_per_bit
        ) * 1e-12
        
        completion_time = now_ns + int(total_latency_ns)
        
        return completion_time, total_energy_j
    
    def _get_congestion_factor(self) -> float:
        """Compute simple congestion multiplier."""
        # Simplified: assume uniform load, compare to link capacity
        # If offered load > capacity, add delay
        # This is very approximate
        return 1.1  # Fixed small penalty for now

