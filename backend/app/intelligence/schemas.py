"""Pydantic v2 schemas for Phase 9 FastAPI Investigation endpoints.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class PriorityListItem(BaseModel):
    """Summarized prioritized entity in listing view."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    priority_run_id: uuid.UUID
    entity_type: str
    entity_id: str
    priority_score: float
    priority_band: str
    priority_rank: int
    subsystem_scores: Dict[str, float]
    active_subsystems_count: int
    independent_evidence_count: int
    confidence_score: float
    confidence_band: str
    created_at: datetime


class PrioritiesListResponse(BaseModel):
    """Paginated list of prioritized entities."""

    total_count: int
    limit: int
    offset: int
    items: List[PriorityListItem]


class EntityPriorityDetailResponse(BaseModel):
    """Consolidated priority summary for a specific entity."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    priority_run_id: uuid.UUID
    entity_type: str
    entity_id: str
    priority_score: float
    priority_band: str
    priority_rank: int
    subsystem_scores: Dict[str, float]
    active_subsystems_count: int
    independent_evidence_count: int
    total_signals_count: int
    confidence_score: float
    confidence_band: str
    uncertainty_summary: Dict[str, Any]
    suggested_actions: List[str]
    supporting_provenance_ids: List[int]
    deterministic_priority_key: str
    created_at: datetime


class InvestigativeExplanationResponse(BaseModel):
    """Detailed math-grounded 7-point explanation for an entity."""

    model_config = ConfigDict(from_attributes=True)

    entity_type: str
    entity_id: str
    narrative_summary: str
    contributing_subsystems: Dict[str, Any]
    contributing_signals: List[Dict[str, Any]]
    evidence_summary: Dict[str, Any]
    uncertainty_statement: str
    recommended_actions: List[str]
    created_at: datetime


class EntityIntelligenceResponse(BaseModel):
    """Deep consolidated entity intelligence across all upstream phases."""

    entity_type: str
    entity_id: str
    priority: Optional[EntityPriorityDetailResponse] = None
    explanation: Optional[InvestigativeExplanationResponse] = None
    core_metrics: Dict[str, Any] = Field(default_factory=dict)
    ml_anomaly: Optional[Dict[str, Any]] = None
    temporal_summary: Optional[Dict[str, Any]] = None
    graph_summary: Optional[Dict[str, Any]] = None
    correlations_summary: Optional[Dict[str, Any]] = None


class GraphNodeItem(BaseModel):
    """Graph node structured representation for Phase 10 consumption."""

    id: str
    label: str
    type: str  # IP, TRANSACTION, ADDRESS
    priority_score: Optional[float] = None
    priority_band: Optional[str] = None
    anomaly_score: Optional[float] = None
    anomaly_signal: Optional[bool] = None
    epistemic_status: str = "OBSERVED"
    country: Optional[str] = None
    asn: Optional[str] = None
    timestamp: Optional[datetime] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)


class GraphEdgeItem(BaseModel):
    """Graph edge structured representation for Phase 10 consumption."""

    id: str
    source: str
    target: str
    relationship_type: str
    evidence_class: str  # OBSERVED, DERIVED
    weight: float = 1.0
    timestamp: Optional[datetime] = None
    correlation_id: Optional[str] = None
    txid: Optional[str] = None
    provenance_id: Optional[int] = None
    epistemic_status: str = "OBSERVED"
    caveats: Optional[str] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)


class GraphNeighborhoodResponse(BaseModel):
    """Structured graph neighborhood dataset."""

    entity_type: str
    entity_id: str
    hops: int
    nodes: List[GraphNodeItem]
    edges: List[GraphEdgeItem]


class GraphPathStep(BaseModel):
    """Single step in an investigative relationship path."""

    step_number: int
    from_node_id: str
    edge_id: str
    relationship_type: str
    evidence_class: str
    to_node_id: str


class GraphPathResponse(BaseModel):
    """Forensic path response between two graph entities."""

    source_type: str
    source_id: str
    target_type: str
    target_id: str
    found: bool
    path_length: int
    nodes: List[GraphNodeItem] = Field(default_factory=list)
    edges: List[GraphEdgeItem] = Field(default_factory=list)
    steps: List[GraphPathStep] = Field(default_factory=list)
    disclaimer: str = (
        "Observed/derived relationship path. Does not establish legal "
        "identity, ownership, or criminal culpability."
    )


class EntitySearchItem(BaseModel):
    """Entity search item for graph search bar."""

    entity_type: str
    entity_id: str
    label: str
    priority_band: Optional[str] = None
    priority_score: Optional[float] = None
    has_anomaly: bool = False
    attributes: Dict[str, Any] = Field(default_factory=dict)


class EntitySearchResponse(BaseModel):
    """Entity search response."""

    query: str
    results_count: int
    items: List[EntitySearchItem]


class TimelineEventItem(BaseModel):
    """Chronological event record supporting an entity."""

    id: str
    timestamp: datetime
    event_type: str
    evidence_class: str
    description: str
    source_table: str
    details: Dict[str, Any] = Field(default_factory=dict)


class TimelineResponse(BaseModel):
    """Chronological timeline of events for an entity."""

    entity_type: str
    entity_id: str
    total_events: int
    events: List[TimelineEventItem]


class PriorityRunResponse(BaseModel):
    """Investigative intelligence run audit record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    pipeline_version: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    status: str
    total_entities_evaluated: int
    priority_band_counts: Dict[str, Any]
    parameters: Dict[str, Any]
    canonical_result_hash: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime


class PriorityRunsListResponse(BaseModel):
    """Paginated list of historical intelligence runs."""

    total_count: int
    limit: int
    offset: int
    items: List[PriorityRunResponse]


class CreatePriorityRunRequest(BaseModel):
    """Request payload to trigger an investigative priority evaluation run."""

    feature_run_id: Optional[uuid.UUID] = None
    inference_run_id: Optional[uuid.UUID] = None
    temporal_run_id: Optional[uuid.UUID] = None
    correlation_run_id: Optional[uuid.UUID] = None
    parameters: Optional[Dict[str, Any]] = None
