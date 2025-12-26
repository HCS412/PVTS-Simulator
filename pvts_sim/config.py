"""Configuration loading and management."""
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Dict, List

import yaml


@dataclass
class IVFConfig:
    num_centroids: int
    probes: int


@dataclass
class IndexConfig:
    mode: str
    ivf: IVFConfig


@dataclass
class DatasetConfig:
    num_vectors: int
    update_rate_per_day: float


@dataclass
class WorkloadConfig:
    vector_dim: int
    similarity: str
    precision: str
    top_k: int
    qps: int
    concurrency: int
    batch_size: int
    dataset: DatasetConfig
    index: IndexConfig


@dataclass
class TilesConfig:
    num_tiles: int
    local_top_k: int
    clock_ghz: float
    macs_per_cycle: int


@dataclass
class MRAMConfig:
    read_energy_pj_per_bit: float
    write_energy_pj_per_bit: float
    read_latency_ns: float
    write_latency_ns: float
    banks: int
    bank_queue_depth: int
    bank_scheduler: str
    ecc_overhead: float


@dataclass
class SRAMConfig:
    size_kb: int
    read_energy_pj_per_bit: float
    write_energy_pj_per_bit: float


@dataclass
class LineBufferConfig:
    size_bytes: int
    refill_policy: str


@dataclass
class MemoryConfig:
    mram: MRAMConfig
    sram: SRAMConfig
    line_buffer: LineBufferConfig


@dataclass
class BroadcastConfig:
    model: str
    fanout_factor: int


@dataclass
class ReductionConfig:
    model: str
    cluster_size: int


@dataclass
class CongestionConfig:
    enabled: bool


@dataclass
class NoCConfig:
    topology: str
    link_bw_gbps: float
    hop_latency_ns: float
    router_energy_pj_per_bit: float
    link_energy_pj_per_bit: float
    broadcast: BroadcastConfig
    reduction: ReductionConfig
    congestion: CongestionConfig


@dataclass
class GatingConfig:
    enabled: bool
    wake_latency_us: float


@dataclass
class PowerConfig:
    tile_leakage_w: float
    noc_idle_w: float
    gating: GatingConfig


@dataclass
class ArchConfig:
    tiles: TilesConfig
    memory: MemoryConfig
    noc: NoCConfig
    power: PowerConfig


@dataclass
class PCIeConfig:
    enabled: bool
    energy_nj_per_kb: float
    latency_us: float


@dataclass
class SoftwareTaxConfig:
    kernel_launch_us: float
    host_overhead_us: float


@dataclass
class GPUConfig:
    mode: str
    hbm_energy_pj_per_bit: float
    sram_energy_pj_per_bit: float
    compute_energy_pj_per_mac: float
    pcie: PCIeConfig
    software_tax: SoftwareTaxConfig


@dataclass
class BaselineConfig:
    gpu: GPUConfig


@dataclass
class ExperimentsConfig:
    duration_s: float
    seed: int
    report_percentiles: List[int]


@dataclass
class Config:
    workload: WorkloadConfig
    arch: ArchConfig
    baseline: BaselineConfig
    experiments: ExperimentsConfig


def _dict_to_dataclass(cls, data: Dict[str, Any]) -> Any:
    """Recursively convert dict to dataclass."""
    if not hasattr(cls, '__dataclass_fields__'):
        return data
    
    kwargs = {}
    for field_name, field_type in cls.__annotations__.items():
        if field_name not in data:
            continue
        
        value = data[field_name]
        
        # Handle nested dataclasses
        if hasattr(field_type, '__dataclass_fields__'):
            kwargs[field_name] = _dict_to_dataclass(field_type, value)
        # Handle List types
        elif hasattr(field_type, '__origin__') and field_type.__origin__ is list:
            kwargs[field_name] = value
        else:
            kwargs[field_name] = value
    
    return cls(**kwargs)


def load_config(path: str) -> Config:
    """Load configuration from YAML file."""
    with open(path, 'r') as f:
        data = yaml.safe_load(f)
    
    # Build nested dataclasses
    ivf_config = IVFConfig(
        num_centroids=data['workload']['index']['ivf']['num_centroids'],
        probes=data['workload']['index']['ivf']['probes']
    )
    
    index_config = IndexConfig(
        mode=data['workload']['index']['mode'],
        ivf=ivf_config
    )
    
    dataset_config = DatasetConfig(
        num_vectors=data['workload']['dataset']['num_vectors'],
        update_rate_per_day=data['workload']['dataset']['update_rate_per_day']
    )
    
    workload = WorkloadConfig(
        vector_dim=data['workload']['vector_dim'],
        similarity=data['workload']['similarity'],
        precision=data['workload']['precision'],
        top_k=data['workload']['top_k'],
        qps=data['workload']['qps'],
        concurrency=data['workload']['concurrency'],
        batch_size=data['workload']['batch_size'],
        dataset=dataset_config,
        index=index_config
    )
    
    # Build arch config
    tiles_config = TilesConfig(**data['arch']['tiles'])
    
    mram_config = MRAMConfig(**data['arch']['memory']['mram'])
    sram_config = SRAMConfig(**data['arch']['memory']['sram'])
    line_buffer_config = LineBufferConfig(**data['arch']['memory']['line_buffer'])
    memory_config = MemoryConfig(mram=mram_config, sram=sram_config, line_buffer=line_buffer_config)
    
    broadcast_config = BroadcastConfig(**data['arch']['noc']['broadcast'])
    reduction_config = ReductionConfig(**data['arch']['noc']['reduction'])
    congestion_config = CongestionConfig(**data['arch']['noc']['congestion'])
    noc_config = NoCConfig(
        topology=data['arch']['noc']['topology'],
        link_bw_gbps=data['arch']['noc']['link_bw_gbps'],
        hop_latency_ns=data['arch']['noc']['hop_latency_ns'],
        router_energy_pj_per_bit=data['arch']['noc']['router_energy_pj_per_bit'],
        link_energy_pj_per_bit=data['arch']['noc']['link_energy_pj_per_bit'],
        broadcast=broadcast_config,
        reduction=reduction_config,
        congestion=congestion_config
    )
    
    gating_config = GatingConfig(**data['arch']['power']['gating'])
    power_config = PowerConfig(
        tile_leakage_w=data['arch']['power']['tile_leakage_w'],
        noc_idle_w=data['arch']['power']['noc_idle_w'],
        gating=gating_config
    )
    
    arch = ArchConfig(tiles=tiles_config, memory=memory_config, noc=noc_config, power=power_config)
    
    # Build baseline config
    pcie_config = PCIeConfig(**data['baseline']['gpu']['pcie'])
    software_tax_config = SoftwareTaxConfig(**data['baseline']['gpu']['software_tax'])
    gpu_config = GPUConfig(
        mode=data['baseline']['gpu']['mode'],
        hbm_energy_pj_per_bit=data['baseline']['gpu']['hbm_energy_pj_per_bit'],
        sram_energy_pj_per_bit=data['baseline']['gpu']['sram_energy_pj_per_bit'],
        compute_energy_pj_per_mac=data['baseline']['gpu']['compute_energy_pj_per_mac'],
        pcie=pcie_config,
        software_tax=software_tax_config
    )
    baseline = BaselineConfig(gpu=gpu_config)
    
    experiments = ExperimentsConfig(**data['experiments'])
    
    return Config(
        workload=workload,
        arch=arch,
        baseline=baseline,
        experiments=experiments
    )


def hash_config(cfg: Config) -> str:
    """Generate a stable hash of configuration."""
    # Convert to dict (simplified - just stringify and hash)
    config_str = json.dumps({
        'workload': {
            'vector_dim': cfg.workload.vector_dim,
            'top_k': cfg.workload.top_k,
            'qps': cfg.workload.qps,
            'num_vectors': cfg.workload.dataset.num_vectors,
        },
        'arch': {
            'num_tiles': cfg.arch.tiles.num_tiles,
            'macs_per_cycle': cfg.arch.tiles.macs_per_cycle,
        },
        'seed': cfg.experiments.seed,
    }, sort_keys=True)
    
    return hashlib.sha256(config_str.encode()).hexdigest()[:16]

