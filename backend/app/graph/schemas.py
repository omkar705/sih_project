"""Pydantic schemas for Phase 5 Evidence Graph Engine API/Service layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid
from pydantic import BaseModel, Field


class GraphBuildRequest(BaseModel):
    """Parameters for initiating an in-memory evidence graph projection."""

    graph_version: str = Field(
        default="1.0.0", description="Semantic version of the graph construction engine"
    )
    validate_projection: bool = Field(
        default=True, description="Whether to execute the 10-point validation suite"
    )


class GraphNodeSummary(BaseModel):
    """Summary representation of a graph node."""

    node_id: str
    node_type: str
    canonical_id: str
    attributes: Dict[str, Any] = Field(default_factory=dict)


class GraphEdgeSummary(BaseModel):
    """Summary representation of a graph edge."""

    edge_id: str
    relationship_type: str
    source_node_id: str
    target_node_id: str
    evidence_class: str
    attributes: Dict[str, Any] = Field(default_factory=dict)


class GraphBuildSummary(BaseModel):
    """Comprehensive summary of an evidence graph projection run."""

    graph_run_id: uuid.UUID
    status: str
    canonical_graph_hash: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    total_nodes: int = 0
    total_edges: int = 0
    ip_nodes_count: int = 0
    transaction_nodes_count: int = 0
    address_nodes_count: int = 0
    observed_edges_count: int = 0
    derived_edges_count: int = 0
    node_counts_by_type: Dict[str, int] = Field(default_factory=dict)
    edge_counts_by_type: Dict[str, int] = Field(default_factory=dict)
    validation_passed: bool = False
    validation_summary: Dict[str, Any] = Field(default_factory=dict)
    error_message: Optional[str] = None
