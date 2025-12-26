"""GPU baseline model."""
import numpy as np

from pvts_sim.types import GPUResults, LatencyStats


class GPUModel:
    """Models GPU baseline performance."""
    
    def __init__(self, config):
        self.config = config
        self.gpu_config = config.baseline.gpu
        
    def compute_results(self, num_queries: int, workload_config) -> GPUResults:
        """
        Compute GPU baseline results.
        
        Returns GPUResults
        """
        # Per-query computation
        vector_dim = workload_config.vector_dim
        num_vectors = workload_config.dataset.num_vectors
        batch_size = workload_config.batch_size
        top_k = workload_config.top_k
        
        # HBM reads: read all vectors
        bits_per_element = 8  # int8
        total_read_bits = num_vectors * vector_dim * bits_per_element
        hbm_read_energy_j = total_read_bits * self.gpu_config.hbm_energy_pj_per_bit * 1e-12
        
        # Compute energy: all vector comparisons
        total_macs = num_vectors * vector_dim
        compute_energy_j = total_macs * self.gpu_config.compute_energy_pj_per_mac * 1e-12
        
        # SRAM energy for intermediate results (simplified)
        sram_bits = top_k * (32 + 16)  # top-k results
        sram_energy_j = sram_bits * self.gpu_config.sram_energy_pj_per_bit * 1e-12
        
        # PCIe transfer
        pcie_energy_j = 0.0
        pcie_latency_us = 0.0
        if self.gpu_config.pcie.enabled:
            # Transfer query vector and results
            query_kb = (vector_dim * bits_per_element) / (8 * 1024)
            result_kb = (top_k * (32 + 16)) / (8 * 1024)
            total_kb = query_kb + result_kb
            pcie_energy_j = total_kb * self.gpu_config.pcie.energy_nj_per_kb * 1e-9
            pcie_latency_us = self.gpu_config.pcie.latency_us
        
        # Software tax
        kernel_launch_us = self.gpu_config.software_tax.kernel_launch_us
        host_overhead_us = self.gpu_config.software_tax.host_overhead_us
        
        # Compute time (simplified: assume perfect utilization)
        # GPU throughput: assume 1 TFLOPS = 1e12 ops/s
        gpu_tflops = 10.0  # Assume 10 TFLOPS GPU
        compute_time_us = (total_macs / (gpu_tflops * 1e12)) * 1e6
        
        # Total latency per query
        base_latency_us = compute_time_us + pcie_latency_us + kernel_launch_us + host_overhead_us
        
        # Mode adjustments
        if self.gpu_config.mode == 'optimistic':
            # Optimistic: reduce software tax, assume batching efficiency
            base_latency_us *= 0.7
            kernel_launch_us *= 0.5
        
        # Total energy per query
        energy_per_query_j = hbm_read_energy_j + compute_energy_j + sram_energy_j + pcie_energy_j
        
        # Generate latency distribution (simplified: all queries have similar latency)
        latencies_us = np.random.normal(base_latency_us, base_latency_us * 0.1, num_queries)
        latencies_us = np.maximum(latencies_us, base_latency_us * 0.5)  # Floor
        
        latency_stats = LatencyStats(
            mean_us=float(np.mean(latencies_us)),
            p50_us=float(np.percentile(latencies_us, 50)),
            p95_us=float(np.percentile(latencies_us, 95)),
            p99_us=float(np.percentile(latencies_us, 99)),
            min_us=float(np.min(latencies_us)),
            max_us=float(np.max(latencies_us))
        )
        
        total_energy_j = energy_per_query_j * num_queries
        
        # Throughput (simplified: assume can handle QPS)
        duration_s = self.config.experiments.duration_s
        throughput_qps = num_queries / duration_s if duration_s > 0 else 0.0
        
        return GPUResults(
            energy_per_query_j=energy_per_query_j,
            total_energy_j=total_energy_j,
            queries_completed=num_queries,
            latency=latency_stats,
            throughput_qps=throughput_qps,
            mode=self.gpu_config.mode
        )

