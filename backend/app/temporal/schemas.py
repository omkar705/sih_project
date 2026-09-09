"""Pydantic request and response schemas for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any
import uuid
from pydantic import BaseModel, ConfigDict, Field


class TemporalAnalysisRequest(BaseModel):
    """Configuration parameters for a temporal intelligence analysis run."""
    model_config = ConfigDict(extra="forbid")

    start_time: datetime | None = Field(None, description="Optional UTC start filter")
    end_time: datetime | None = Field(None, description="Optional UTC end filter")
    window_seconds: float = Field(30.0, ge=1.0, description="Temporal window duration in seconds")
    step_seconds: float = Field(10.0, ge=1.0, description="Sliding window step in seconds")
    burst_threshold: int = Field(5, ge=2, description="Minimum events to qualify as an activity burst")
    velocity_rate_threshold: float = Field(2.0, ge=0.1, description="Minimum tx/sec to qualify as velocity spike")
    min_value_satoshis: int = Field(100_000_000, ge=1, description="Minimum satoshis for value velocity flow")
    coordination_min_entities: int = Field(2, ge=2, description="Minimum entities for coordinated activity")
    min_repetitions: int = Field(2, ge=2, description="Minimum recurrences for repeated relationship")
    analysis_version: str = Field("1.0.0", description="Algorithm and analysis rule version")


class TemporalFindingResponse(BaseModel):
    """Analytical finding DTO."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    finding_type: str
    entity_type: str
    entity_id: str
    window_start: datetime
    window_end: datetime
    event_count: int
    elapsed_seconds: float
    value_satoshis: int | None = None
    supporting_transaction_ids: list[str] = Field(default_factory=list)
    supporting_network_observation_ids: list[str] = Field(default_factory=list)
    supporting_unified_observation_ids: list[str] = Field(default_factory=list)
    supporting_correlation_ids: list[str] = Field(default_factory=list)
    supporting_provenance_ids: list[str] = Field(default_factory=list)
    evidence_class: str
    explanation: str
    parameters: dict[str, Any] = Field(default_factory=dict)
    deterministic_finding_key: str
    created_at: datetime


class TemporalAnalysisResponse(BaseModel):
    """Summary of a completed temporal intelligence analysis run."""
    model_config = ConfigDict(from_attributes=True)

    run_id: uuid.UUID
    status: str
    analysis_version: str
    findings_count: int
    canonical_result_hash: str | None = None
    duration_ms: float | None = None
    findings: list[TemporalFindingResponse] = Field(default_factory=list)
