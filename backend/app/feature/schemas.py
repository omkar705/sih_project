"""Pydantic schemas for Phase 7 Behavioral Feature Engine API and service.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field


class FeatureExtractionRequest(BaseModel):
    """Request payload for executing behavioral feature extraction."""
    start_time: datetime | None = Field(default=None, description="UTC start bound")
    end_time: datetime | None = Field(default=None, description="UTC end bound")
    feature_set_version: str = Field(default="1.0.0", description="Feature schema version")
    algorithm_version: str = Field(default="1.0.0", description="Extraction algorithm version")
    entity_types: list[str] = Field(
        default=["IP", "TRANSACTION", "ADDRESS"],
        description="Entity scopes to extract: IP, TRANSACTION, ADDRESS",
    )
    batch_size: int = Field(default=1000, ge=1, le=10000)

    model_config = ConfigDict(extra="forbid")


class BehavioralFeatureRecordResponse(BaseModel):
    """API response representation of a single behavioral feature vector."""
    entity_type: str
    entity_id: str
    feature_set_version: str
    activity_count: int
    total_satoshis: int | None
    graph_degree: int
    temporal_burst_count: int
    motif_count: int
    correlation_count: int
    feature_values: dict[str, Any]
    supporting_transaction_ids: list[str]
    supporting_network_observation_ids: list[str]
    supporting_unified_observation_ids: list[str]
    supporting_address_ids: list[str]
    supporting_correlation_ids: list[str]
    supporting_temporal_finding_ids: list[str]
    supporting_provenance_ids: list[int]
    deterministic_feature_key: str

    model_config = ConfigDict(from_attributes=True)


class FeatureExtractionResponse(BaseModel):
    """API response for a completed feature extraction run."""
    run_id: uuid.UUID
    status: str
    feature_set_version: str
    algorithm_version: str
    total_entities_processed: int
    total_records_generated: int
    canonical_result_hash: str
    duration_ms: float
    records: list[BehavioralFeatureRecordResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
