# PVTS-Simulator

Discrete-event simulator for PVTS (Persistent Vector Tile System) vs GPU baseline.

## Overview

This simulator models a hardware accelerator architecture for vector similarity search, comparing:
- **PVTS Architecture**: Custom tile-based accelerator with MRAM/SRAM hierarchy, NoC interconnect, and hierarchical topK aggregation
- **GPU Baseline**: Traditional GPU-based approach with HBM and compute costs

## Features

- Discrete-event simulation with detailed timing and energy modeling
- Models key architecture components:
  - MRAM bank conflicts and queueing
  - SRAM line buffers
  - Tile-local compute (MAC operations)
  - Network-on-Chip (NoC) with congestion
  - Hierarchical topK merge
  - Leakage power and power gating
- GPU baseline with realistic software overhead
- Configurable via YAML
- Deterministic simulation with seed control

## Installation

```bash
# Clone the repository
git clone https://github.com/HCS412/PVTS-Simulator.git
cd PVTS-Simulator

# Install dependencies
pip install -e .
```

## Requirements

- Python 3.10+
- Dependencies: pyyaml, numpy, pandas, matplotlib

## Quick Start

Run the default configuration:

```bash
python -m pvts_sim.cli run --config configs/default.yaml
```

Or use the installed script:

```bash
pvts run --config configs/default.yaml
```

## Output

Simulation results are written to `outputs/runs/<timestamp>/`:
- `results.json`: Complete results with PVTS and GPU metrics
- `summary.csv`: One-row summary for easy comparison

Example output:
```
============================================================
SIMULATION COMPLETE
============================================================
PVTS:
  Queries completed: 1500
  Energy/query: 45.2 µJ
  Latency (p95): 1234.5 µs
  Throughput: 500.0 QPS

GPU Baseline (realtime):
  Energy/query: 156.3 µJ
  Latency (p95): 567.8 µs
  Throughput: 500.0 QPS

Energy Efficiency:
  PVTS vs GPU: 0.29x

Outputs written to: outputs/runs/20231215_143022
============================================================
```

## Configuration

Edit `configs/default.yaml` to customize:
- Workload parameters (vector dimension, QPS, dataset size)
- Architecture parameters (number of tiles, memory config, NoC topology)
- Baseline GPU configuration
- Experiment settings (duration, seed)

## Testing

Run the smoke test:

```bash
python -m pytest tests/test_smoke.py -v
```

## Project Structure

```
pvts-simulator/
├── configs/           # Configuration files
├── pvts_sim/          # Simulator source code
│   ├── arch/          # Architecture models
│   ├── baseline/      # GPU baseline model
│   ├── sim/           # Simulation engine
│   ├── workload/      # Workload generation
│   └── analysis/      # Analysis utilities
├── tests/             # Test suite
└── outputs/           # Simulation outputs
```

## Architecture Components

### MRAM Model (`arch/mram.py`)
- Multi-bank architecture with queuing
- Bank conflict modeling
- ECC overhead
- Read/write energy and latency

### Tile Model (`arch/tile.py`)
- MRAM → SRAM line buffer → MAC pipeline
- Local topK computation
- Per-tile energy breakdown

### NoC Model (`arch/noc.py`)
- Tree multicast for query broadcast
- Mesh topology for result collection
- Congestion modeling
- Router and link energy

### Power Model (`arch/power.py`)
- Dynamic energy from operations
- Leakage power (tile and NoC)
- Optional power gating

## Development

To modify or extend the simulator:

1. Edit configuration in `configs/`
2. Modify architecture models in `pvts_sim/arch/`
3. Adjust workload patterns in `pvts_sim/workload/`
4. Run tests to verify: `pytest tests/`

## License

MIT License

## Authors

HCS412 Project Team

