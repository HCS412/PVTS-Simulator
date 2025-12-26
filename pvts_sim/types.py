"""Core type definitions for PVTS simulator."""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Query:
    """Represents a single query."""
    query_id: int
    arrival_time_ns: int
    vector_dim: int
    batch_size: int = 1


@dataclass
class EnergyBreakdown:
    """Energy breakdown by component in Joules."""
    mram_read_j: float = 0.0
    mram_write_j: float = 0.0
    sram_read_j: float = 0.0
    sram_write_j: float = 0.0
    compute_j: float = 0.0
    noc_j: float = 0.0
    leakage_j: float = 0.0
    total_j: float = 0.0

    def add(self, other: 'EnergyBreakdown') -> None:
        """Add another breakdown to this one."""
        self.mram_read_j += other.mram_read_j
        self.mram_write_j += other.mram_write_j
        self.sram_read_j += other.sram_read_j
        self.sram_write_j += other.sram_write_j
        self.compute_j += other.compute_j
        self.noc_j += other.noc_j
        self.leakage_j += other.leakage_j
        self.total_j += other.total_j


@dataclass
class LatencyStats:
    """Latency statistics in microseconds."""
    mean_us: float
    p50_us: float
    p95_us: float
    p99_us: float
    min_us: float
    max_us: float


@dataclass
class PVTSResults:
    """Results for PVTS architecture."""
    energy_per_query_j: float
    total_energy_j: float
    queries_completed: int
    latency: LatencyStats
    energy_breakdown: EnergyBreakdown
    throughput_qps: float
    utilization: float


@dataclass
class GPUResults:
    """Results for GPU baseline."""
    energy_per_query_j: float
    total_energy_j: float
    queries_completed: int
    latency: LatencyStats
    throughput_qps: float
    mode: str  # 'realtime' or 'optimistic'


@dataclass
class RunResults:
    """Complete results from a simulation run."""
    config_hash: str
    start_time_iso: str
    duration_s: float
    pvts: PVTSResults
    gpu: GPUResults


@dataclass
class Event:
    """Discrete event for simulation."""
    time_ns: int
    kind: str
    payload: Dict
    seq: int

    def __lt__(self, other: 'Event') -> bool:
        """Compare events for priority queue (earlier time first, then seq)."""
        if self.time_ns != other.time_ns:
            return self.time_ns < other.time_ns
        return self.seq < other.seq

