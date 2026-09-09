"""Scenario and tiered dataset generation helpers for Phase 12 pipeline integration.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from enum import Enum
import os
from typing import Any, Dict, Optional

from app.synthetic.config import GeneratorConfig, ScenarioWeightConfig
from app.synthetic.generate import generate_dataset


class DatasetTier(str, Enum):
    """Dataset sizing tiers for empirical benchmarking and CI."""

    SMALL = "SMALL"          # ~50 txs, ~50 obs (~100 total records)
    MEDIUM = "MEDIUM"        # ~250 txs, ~250 obs (~500 total records)
    LARGE = "LARGE"          # ~1,000 txs, ~1,000 obs (~2,000 total records)
    DEMO = "DEMO"            # Balanced mix for dynamic investigator narrative


def get_tier_weights(tier: DatasetTier) -> ScenarioWeightConfig:
    """Return scenario weights calibrated to dataset size tier."""
    if tier == DatasetTier.SMALL:
        return ScenarioWeightConfig(
            normal_low_frequency_count=15,
            exchange_high_volume_count=2,
            normal_fan_out_count=2,
            normal_fan_in_count=2,
            burst_activity_count=1,
            rapid_multihop_count=1,
            high_fan_in_count=1,
            high_fan_out_count=1,
            layering_chain_count=1,
            coordinated_activity_count=1,
            unusual_temporal_association_count=1,
        )
    elif tier == DatasetTier.MEDIUM:
        return ScenarioWeightConfig(
            normal_low_frequency_count=70,
            exchange_high_volume_count=8,
            normal_fan_out_count=8,
            normal_fan_in_count=8,
            burst_activity_count=4,
            rapid_multihop_count=4,
            high_fan_in_count=4,
            high_fan_out_count=4,
            layering_chain_count=4,
            coordinated_activity_count=4,
            unusual_temporal_association_count=4,
        )
    elif tier == DatasetTier.LARGE:
        return ScenarioWeightConfig(
            normal_low_frequency_count=300,
            exchange_high_volume_count=30,
            normal_fan_out_count=30,
            normal_fan_in_count=30,
            burst_activity_count=15,
            rapid_multihop_count=15,
            high_fan_in_count=15,
            high_fan_out_count=15,
            layering_chain_count=15,
            coordinated_activity_count=15,
            unusual_temporal_association_count=15,
        )
    else:  # DEMO
        return ScenarioWeightConfig(
            normal_low_frequency_count=30,
            exchange_high_volume_count=4,
            normal_fan_out_count=4,
            normal_fan_in_count=4,
            burst_activity_count=2,
            rapid_multihop_count=2,
            high_fan_in_count=2,
            high_fan_out_count=2,
            layering_chain_count=2,
            coordinated_activity_count=2,
            unusual_temporal_association_count=2,
        )


def generate_tiered_dataset(
    tier: DatasetTier = DatasetTier.SMALL,
    output_dir: str = "data/generated",
    seed: int = 42,
    time_window_hours: float = 72.0,
) -> Dict[str, Any]:
    """Generate a reproducible synthetic evidence package for the given tier."""
    os.makedirs(output_dir, exist_ok=True)
    weights = get_tier_weights(tier)
    ambient_count = 10 if tier == DatasetTier.SMALL else (50 if tier == DatasetTier.MEDIUM else 200)

    config = GeneratorConfig(
        seed=seed,
        output_dir=output_dir,
        time_window_hours=time_window_hours,
        scenario_weights=weights,
        ambient_network_observation_count=ambient_count,
        validate_output=True,
    )

    return generate_dataset(config)
