"""Index model for determining search parameters."""
from typing import Tuple

from pvts_sim.types import Query


class IndexModel:
    """Models index structure and search characteristics."""
    
    def __init__(self, config):
        self.config = config
        self.workload_config = config.workload
        self.arch_config = config.arch
        
    def get_search_params(self, query: Query) -> Tuple[int, int]:
        """
        Get search parameters for a query.
        
        Returns (vectors_per_tile, candidates_per_tile)
        """
        num_vectors = self.workload_config.dataset.num_vectors
        num_tiles = self.arch_config.tiles.num_tiles
        
        if self.workload_config.index.mode == 'brute_force':
            # Each tile searches its shard
            vectors_per_tile = num_vectors // num_tiles
            candidates_per_tile = vectors_per_tile
        elif self.workload_config.index.mode == 'ivf':
            # IVF: search only probed centroids
            # Simplified: distribute probed vectors across tiles
            num_probes = self.workload_config.index.ivf.probes
            num_centroids = self.workload_config.index.ivf.num_centroids
            vectors_per_centroid = num_vectors // num_centroids
            total_candidates = num_probes * vectors_per_centroid
            candidates_per_tile = total_candidates // num_tiles
            vectors_per_tile = num_vectors // num_tiles
        else:
            raise ValueError(f"Unknown index mode: {self.workload_config.index.mode}")
        
        return vectors_per_tile, candidates_per_tile

