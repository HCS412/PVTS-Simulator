"""Command-line interface for PVTS simulator."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path

import pandas as pd

from pvts_sim.config import load_config
from pvts_sim.sim.engine import SimulationEngine


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description='PVTS Simulator')
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Run command
    run_parser = subparsers.add_parser('run', help='Run simulation')
    run_parser.add_argument('--config', type=str, required=True, help='Path to config YAML')
    run_parser.add_argument('--output-dir', type=str, default='outputs/runs', help='Output directory')
    
    args = parser.parse_args()
    
    if args.command == 'run':
        run_simulation(args.config, args.output_dir)
    else:
        parser.print_help()


def run_simulation(config_path: str, output_dir: str):
    """Run simulation with given config."""
    # Load config
    config = load_config(config_path)
    
    # Create output directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    run_dir = Path(output_dir) / timestamp
    run_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Running PVTS simulation...")
    print(f"  Config: {config_path}")
    print(f"  Output: {run_dir}")
    
    # Run simulation
    engine = SimulationEngine(config)
    results = engine.run()
    
    # Write results.json
    results_dict = {
        'config_hash': results.config_hash,
        'start_time_iso': results.start_time_iso,
        'duration_s': results.duration_s,
        'pvts': {
            'energy_per_query_j': results.pvts.energy_per_query_j,
            'total_energy_j': results.pvts.total_energy_j,
            'queries_completed': results.pvts.queries_completed,
            'throughput_qps': results.pvts.throughput_qps,
            'utilization': results.pvts.utilization,
            'latency': {
                'mean_us': results.pvts.latency.mean_us,
                'p50_us': results.pvts.latency.p50_us,
                'p95_us': results.pvts.latency.p95_us,
                'p99_us': results.pvts.latency.p99_us,
                'min_us': results.pvts.latency.min_us,
                'max_us': results.pvts.latency.max_us,
            },
            'energy_breakdown': {
                'mram_read_j': results.pvts.energy_breakdown.mram_read_j,
                'mram_write_j': results.pvts.energy_breakdown.mram_write_j,
                'sram_read_j': results.pvts.energy_breakdown.sram_read_j,
                'sram_write_j': results.pvts.energy_breakdown.sram_write_j,
                'compute_j': results.pvts.energy_breakdown.compute_j,
                'noc_j': results.pvts.energy_breakdown.noc_j,
                'leakage_j': results.pvts.energy_breakdown.leakage_j,
                'total_j': results.pvts.energy_breakdown.total_j,
            }
        },
        'gpu': {
            'energy_per_query_j': results.gpu.energy_per_query_j,
            'total_energy_j': results.gpu.total_energy_j,
            'queries_completed': results.gpu.queries_completed,
            'throughput_qps': results.gpu.throughput_qps,
            'mode': results.gpu.mode,
            'latency': {
                'mean_us': results.gpu.latency.mean_us,
                'p50_us': results.gpu.latency.p50_us,
                'p95_us': results.gpu.latency.p95_us,
                'p99_us': results.gpu.latency.p99_us,
                'min_us': results.gpu.latency.min_us,
                'max_us': results.gpu.latency.max_us,
            }
        }
    }
    
    results_path = run_dir / 'results.json'
    with open(results_path, 'w') as f:
        json.dump(results_dict, f, indent=2)
    
    # Write summary.csv
    summary_data = {
        'timestamp': [timestamp],
        'config_hash': [results.config_hash],
        'pvts_energy_per_query_j': [results.pvts.energy_per_query_j],
        'pvts_latency_p95_us': [results.pvts.latency.p95_us],
        'pvts_throughput_qps': [results.pvts.throughput_qps],
        'gpu_energy_per_query_j': [results.gpu.energy_per_query_j],
        'gpu_latency_p95_us': [results.gpu.latency.p95_us],
        'gpu_throughput_qps': [results.gpu.throughput_qps],
        'energy_ratio': [results.pvts.energy_per_query_j / results.gpu.energy_per_query_j if results.gpu.energy_per_query_j > 0 else 0],
    }
    
    df = pd.DataFrame(summary_data)
    summary_path = run_dir / 'summary.csv'
    df.to_csv(summary_path, index=False)
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"SIMULATION COMPLETE")
    print(f"{'='*60}")
    print(f"PVTS:")
    print(f"  Queries completed: {results.pvts.queries_completed}")
    print(f"  Energy/query: {results.pvts.energy_per_query_j*1e6:.2f} µJ")
    print(f"  Latency (p95): {results.pvts.latency.p95_us:.2f} µs")
    print(f"  Throughput: {results.pvts.throughput_qps:.1f} QPS")
    print(f"\nGPU Baseline ({results.gpu.mode}):")
    print(f"  Energy/query: {results.gpu.energy_per_query_j*1e6:.2f} µJ")
    print(f"  Latency (p95): {results.gpu.latency.p95_us:.2f} µs")
    print(f"  Throughput: {results.gpu.throughput_qps:.1f} QPS")
    print(f"\nEnergy Efficiency:")
    print(f"  PVTS vs GPU: {results.pvts.energy_per_query_j/results.gpu.energy_per_query_j:.2f}x")
    print(f"\nOutputs written to: {run_dir}")
    print(f"{'='*60}")


if __name__ == '__main__':
    main()

