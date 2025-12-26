"""Discrete-event simulation engine."""
import random
from datetime import datetime
from typing import Dict, List

import numpy as np

from pvts_sim.config import Config
from pvts_sim.types import Query, EnergyBreakdown, LatencyStats, PVTSResults, RunResults
from pvts_sim.sim.event_queue import EventQueue
from pvts_sim.workload.query_gen import generate_arrivals
from pvts_sim.workload.index_model import IndexModel
from pvts_sim.arch.tile import Tile
from pvts_sim.arch.noc import NoC
from pvts_sim.arch.aggregator import Aggregator
from pvts_sim.arch.power import PowerModel
from pvts_sim.baseline.gpu_model import GPUModel


class SimulationEngine:
    """Main discrete-event simulation engine."""
    
    def __init__(self, config: Config):
        self.config = config
        self.rng = random.Random(config.experiments.seed)
        np.random.seed(config.experiments.seed)
        
        # Event queue
        self.eq = EventQueue()
        self.current_time_ns = 0
        
        # Architecture components
        self.index_model = IndexModel(config)
        self.tiles = [Tile(tile_id=i, config=config) for i in range(config.arch.tiles.num_tiles)]
        self.noc = NoC(config)
        self.aggregator = Aggregator(config)
        self.power_model = PowerModel(config)
        
        # GPU baseline
        self.gpu_model = GPUModel(config)
        
        # Tracking
        self.queries_in_flight = 0
        self.max_concurrency = config.workload.concurrency
        self.query_start_times: Dict[int, int] = {}
        self.query_end_times: Dict[int, int] = {}
        self.query_energies: Dict[int, EnergyBreakdown] = {}
        
    def run(self) -> RunResults:
        """Run the simulation and return results."""
        start_time_iso = datetime.now().isoformat()
        
        # Generate query arrivals
        arrivals = generate_arrivals(
            qps=self.config.workload.qps,
            duration_s=self.config.experiments.duration_s,
            rng=self.rng
        )
        
        # Schedule arrivals with concurrency control
        pending_queries = []
        for query_id, arrival_ns in enumerate(arrivals):
            query = Query(
                query_id=query_id,
                arrival_time_ns=arrival_ns,
                vector_dim=self.config.workload.vector_dim,
                batch_size=self.config.workload.batch_size
            )
            pending_queries.append(query)
        
        # Schedule initial queries up to concurrency limit
        for query in pending_queries[:self.max_concurrency]:
            self.eq.push(query.arrival_time_ns, 'QUERY_ARRIVAL', {'query': query})
        
        pending_idx = self.max_concurrency
        
        # Process events
        while not self.eq.empty():
            event = self.eq.pop()
            self.current_time_ns = event.time_ns
            
            if event.kind == 'QUERY_ARRIVAL':
                self._handle_query_arrival(event.payload['query'])
            elif event.kind == 'QUERY_BROADCAST_DONE':
                self._handle_broadcast_done(event.payload)
            elif event.kind == 'TILE_SEARCH_DONE':
                self._handle_tile_done(event.payload)
            elif event.kind == 'QUERY_COMPLETE':
                self._handle_query_complete(event.payload)
                # Schedule next pending query if any
                if pending_idx < len(pending_queries):
                    next_query = pending_queries[pending_idx]
                    # Ensure it arrives after current time
                    actual_arrival = max(next_query.arrival_time_ns, self.current_time_ns)
                    self.eq.push(actual_arrival, 'QUERY_ARRIVAL', {'query': next_query})
                    pending_idx += 1
        
        # Compute PVTS results
        pvts_results = self._compute_pvts_results()
        
        # Compute GPU baseline results
        gpu_results = self.gpu_model.compute_results(
            num_queries=len(self.query_end_times),
            workload_config=self.config.workload
        )
        
        from pvts_sim.config import hash_config
        return RunResults(
            config_hash=hash_config(self.config),
            start_time_iso=start_time_iso,
            duration_s=self.config.experiments.duration_s,
            pvts=pvts_results,
            gpu=gpu_results
        )
    
    def _handle_query_arrival(self, query: Query) -> None:
        """Handle a query arrival."""
        self.queries_in_flight += 1
        self.query_start_times[query.query_id] = self.current_time_ns
        self.query_energies[query.query_id] = EnergyBreakdown()
        
        # Broadcast query to all tiles
        query_bits = query.vector_dim * 8  # int8
        broadcast_done_ns, broadcast_energy_j = self.noc.broadcast(query_bits, self.current_time_ns)
        
        self.query_energies[query.query_id].noc_j += broadcast_energy_j
        self.eq.push(broadcast_done_ns, 'QUERY_BROADCAST_DONE', {
            'query_id': query.query_id,
            'query': query
        })
    
    def _handle_broadcast_done(self, payload: dict) -> None:
        """Handle broadcast completion - start tile searches."""
        query = payload['query']
        query_id = payload['query_id']
        
        # Get search parameters from index model
        vectors_per_tile, candidates_per_tile = self.index_model.get_search_params(query)
        
        # Schedule tile searches
        for tile in self.tiles:
            tile_done_ns, tile_energy = tile.search(
                query=query,
                candidates=candidates_per_tile,
                start_time_ns=self.current_time_ns
            )
            
            # Accumulate energy
            self.query_energies[query_id].mram_read_j += tile_energy.mram_read_j
            self.query_energies[query_id].sram_read_j += tile_energy.sram_read_j
            self.query_energies[query_id].sram_write_j += tile_energy.sram_write_j
            self.query_energies[query_id].compute_j += tile_energy.compute_j
            
            self.eq.push(tile_done_ns, 'TILE_SEARCH_DONE', {
                'query_id': query_id,
                'tile_id': tile.tile_id,
                'query': query
            })
    
    def _handle_tile_done(self, payload: dict) -> None:
        """Handle tile search completion."""
        query_id = payload['query_id']
        query = payload['query']
        
        # Check if all tiles done for this query (simplified: track per query)
        # For simplicity, we schedule aggregation when last tile completes
        # In reality we'd track completion count per query
        # Here we approximate: schedule aggregation at the time the last tile would complete
        
        # Send results to aggregator via NoC
        result_bits = self.config.arch.tiles.local_top_k * (32 + 16)  # id + score
        send_done_ns, send_energy_j = self.noc.send_result(
            src_tile=payload['tile_id'],
            bits=result_bits,
            now_ns=self.current_time_ns
        )
        
        self.query_energies[query_id].noc_j += send_energy_j
        
        # Simple approach: check if this is the last tile (tile_id == num_tiles - 1)
        if payload['tile_id'] == self.config.arch.tiles.num_tiles - 1:
            # All tiles done, aggregate
            merge_done_ns, merge_energy = self.aggregator.merge(
                num_tiles=self.config.arch.tiles.num_tiles,
                local_top_k=self.config.arch.tiles.local_top_k,
                final_top_k=self.config.workload.top_k,
                start_time_ns=max(send_done_ns, self.current_time_ns)
            )
            
            self.query_energies[query_id].sram_read_j += merge_energy.sram_read_j
            self.query_energies[query_id].sram_write_j += merge_energy.sram_write_j
            
            self.eq.push(merge_done_ns, 'QUERY_COMPLETE', {'query_id': query_id})
    
    def _handle_query_complete(self, payload: dict) -> None:
        """Handle query completion."""
        query_id = payload['query_id']
        self.query_end_times[query_id] = self.current_time_ns
        self.queries_in_flight -= 1
    
    def _compute_pvts_results(self) -> PVTSResults:
        """Compute final PVTS results."""
        # Latency statistics
        latencies_us = []
        for query_id in self.query_end_times:
            if query_id in self.query_start_times:
                latency_ns = self.query_end_times[query_id] - self.query_start_times[query_id]
                latencies_us.append(latency_ns / 1000.0)
        
        if not latencies_us:
            latencies_us = [0.0]
        
        latencies_us = np.array(latencies_us)
        percentiles = self.config.experiments.report_percentiles
        
        latency_stats = LatencyStats(
            mean_us=float(np.mean(latencies_us)),
            p50_us=float(np.percentile(latencies_us, 50)),
            p95_us=float(np.percentile(latencies_us, 95)),
            p99_us=float(np.percentile(latencies_us, 99)),
            min_us=float(np.min(latencies_us)),
            max_us=float(np.max(latencies_us))
        )
        
        # Energy totals
        total_energy_breakdown = EnergyBreakdown()
        for energy in self.query_energies.values():
            total_energy_breakdown.add(energy)
        
        # Add leakage energy
        sim_duration_s = self.current_time_ns / 1e9
        leakage_j = self.power_model.compute_leakage(
            duration_s=sim_duration_s,
            utilization=0.5  # Simplified
        )
        total_energy_breakdown.leakage_j = leakage_j
        
        # Total energy
        total_energy_breakdown.total_j = (
            total_energy_breakdown.mram_read_j +
            total_energy_breakdown.mram_write_j +
            total_energy_breakdown.sram_read_j +
            total_energy_breakdown.sram_write_j +
            total_energy_breakdown.compute_j +
            total_energy_breakdown.noc_j +
            total_energy_breakdown.leakage_j
        )
        
        num_queries = len(self.query_end_times)
        energy_per_query_j = total_energy_breakdown.total_j / num_queries if num_queries > 0 else 0.0
        
        throughput_qps = num_queries / sim_duration_s if sim_duration_s > 0 else 0.0
        
        return PVTSResults(
            energy_per_query_j=energy_per_query_j,
            total_energy_j=total_energy_breakdown.total_j,
            queries_completed=num_queries,
            latency=latency_stats,
            energy_breakdown=total_energy_breakdown,
            throughput_qps=throughput_qps,
            utilization=0.5  # Simplified
        )

