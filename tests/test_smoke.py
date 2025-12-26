"""Smoke test for PVTS simulator."""
import json
import os
import tempfile
from pathlib import Path

try:
    import pytest
except ImportError:
    pytest = None

from pvts_sim.config import load_config
from pvts_sim.sim.engine import SimulationEngine


def test_smoke():
    """
    Smoke test: run default config and verify outputs exist with valid metrics.
    """
    # Load default config
    config_path = Path(__file__).parent.parent / 'configs' / 'default.yaml'
    assert config_path.exists(), f"Config file not found: {config_path}"
    
    config = load_config(str(config_path))
    
    # Create temp output directory
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir)
        
        # Run simulation
        engine = SimulationEngine(config)
        results = engine.run()
        
        # Verify PVTS results
        assert results.pvts is not None
        assert results.pvts.energy_per_query_j > 0, "PVTS energy_per_query_j should be > 0"
        assert results.pvts.latency.p95_us > 0, "PVTS latency p95 should be > 0"
        assert results.pvts.queries_completed > 0, "Should complete at least one query"
        
        # Verify GPU results
        assert results.gpu is not None
        assert results.gpu.energy_per_query_j > 0, "GPU energy_per_query_j should be > 0"
        assert results.gpu.latency.p95_us > 0, "GPU latency p95 should be > 0"
        
        # Verify energy breakdown
        eb = results.pvts.energy_breakdown
        assert eb.total_j > 0, "Total energy should be > 0"
        assert eb.compute_j > 0, "Compute energy should be > 0"
        assert eb.mram_read_j > 0, "MRAM read energy should be > 0"
        
        # Verify latency stats are reasonable
        assert results.pvts.latency.min_us <= results.pvts.latency.mean_us
        assert results.pvts.latency.mean_us <= results.pvts.latency.max_us
        assert results.pvts.latency.p50_us <= results.pvts.latency.p95_us
        assert results.pvts.latency.p95_us <= results.pvts.latency.p99_us
        
        print(f"\n✓ Smoke test passed!")
        print(f"  PVTS energy/query: {results.pvts.energy_per_query_j*1e6:.2f} µJ")
        print(f"  PVTS latency (p95): {results.pvts.latency.p95_us:.2f} µs")
        print(f"  GPU energy/query: {results.gpu.energy_per_query_j*1e6:.2f} µJ")
        print(f"  Queries completed: {results.pvts.queries_completed}")


def test_cli_integration():
    """
    Test CLI runs and produces output files.
    """
    from pvts_sim.cli import run_simulation
    
    config_path = Path(__file__).parent.parent / 'configs' / 'default.yaml'
    
    with tempfile.TemporaryDirectory() as tmpdir:
        output_dir = Path(tmpdir) / 'runs'
        
        # Run simulation via CLI
        run_simulation(str(config_path), str(output_dir))
        
        # Find the output directory (should be timestamped)
        run_dirs = list(output_dir.glob('*'))
        assert len(run_dirs) == 1, "Should create exactly one run directory"
        
        run_dir = run_dirs[0]
        
        # Check results.json exists and is valid
        results_json = run_dir / 'results.json'
        assert results_json.exists(), "results.json should exist"
        
        with open(results_json, 'r') as f:
            data = json.load(f)
        
        assert 'pvts' in data
        assert 'gpu' in data
        assert data['pvts']['energy_per_query_j'] > 0
        assert data['pvts']['latency']['p95_us'] > 0
        assert data['gpu']['energy_per_query_j'] > 0
        
        # Check summary.csv exists
        summary_csv = run_dir / 'summary.csv'
        assert summary_csv.exists(), "summary.csv should exist"
        
        # Verify CSV has content
        with open(summary_csv, 'r') as f:
            lines = f.readlines()
            assert len(lines) >= 2, "CSV should have header and data row"
        
        print(f"\n✓ CLI integration test passed!")
        print(f"  Output directory: {run_dir}")


if __name__ == '__main__':
    # Allow running test directly
    test_smoke()
    test_cli_integration()

