"""Configuration models for the synthetic dataset generation engine."""

from datetime import datetime, timezone
from typing import Dict, Optional
from pydantic import BaseModel, Field


class ScenarioWeightConfig(BaseModel):
    """Configuration for scenario execution counts in a generation run."""

    # Benign Scenarios (Simulation Labels)
    normal_low_frequency_count: int = Field(default=35, description="Number of low-frequency normal transfers")
    exchange_high_volume_count: int = Field(default=8, description="Number of exchange withdrawal batch batches")
    normal_fan_out_count: int = Field(default=10, description="Number of payroll/merchant fan-out disbursements")
    normal_fan_in_count: int = Field(default=10, description="Number of wallet consolidation fan-in transactions")

    # Suspicious-Like Scenarios (Simulation Labels, not crime verdicts)
    burst_activity_count: int = Field(default=4, description="Number of rapid velocity transaction bursts")
    rapid_multihop_count: int = Field(default=5, description="Number of rapid sequential pass-through chains")
    high_fan_in_count: int = Field(default=4, description="Number of anomalous high fan-in sweep clusters")
    high_fan_out_count: int = Field(default=4, description="Number of anomalous high fan-out scatter clusters")
    layering_chain_count: int = Field(default=5, description="Number of peeling chain layering sequences")
    coordinated_activity_count: int = Field(default=4, description="Number of synchronized multi-entity groups")
    unusual_temporal_association_count: int = Field(
        default=5, description="Number of abnormal relay/blockchain temporal associations"
    )


class GeneratorConfig(BaseModel):
    """Master configuration for deterministic synthetic dataset generation."""

    dataset_version: str = Field(default="1.0.0", description="Dataset schema version")
    generator_version: str = Field(default="1.0.0", description="Synthetic engine version")
    seed: int = Field(default=42, description="Random seed for full determinism")
    output_dir: str = Field(default="data/generated", description="Directory to write generated dataset")
    start_time: datetime = Field(
        default_factory=lambda: datetime(2026, 3, 1, 0, 0, 0, tzinfo=timezone.utc),
        description="Dataset observation window start timestamp (UTC)",
    )
    time_window_hours: float = Field(default=72.0, description="Dataset observation window duration in hours")
    
    # Export options
    export_normalized_csv: bool = Field(default=True, description="Export relational normalized CSV tables")
    export_unified_csv: bool = Field(default=True, description="Export flat SIH-compatible observations.csv")
    validate_output: bool = Field(default=True, description="Run validation engine on generated output")

    # Scenario Weights
    scenario_weights: ScenarioWeightConfig = Field(default_factory=ScenarioWeightConfig)

    # Optional network background noise
    ambient_network_observation_count: int = Field(
        default=60, description="Uncorrelated P2P background gossip observations"
    )

    class Config:
        arbitrary_types_allowed = True
