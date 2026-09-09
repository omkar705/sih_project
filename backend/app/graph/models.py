"""Domain models and typed representations for Phase 5 Evidence Graph Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Evidence Representation, NOT Attribution: Graph represents observed telemetry
   and confirmed transaction co-occurrences. Never creates "person", "criminal",
   or "wallet owner" entities.
2. In-Memory Analytical Projection: NetworkX MultiDiGraph is projected from
   PostgreSQL source of truth and is 100% reconstructible.
3. Multi-Edge Distinction: Multiple distinct evidence relationships between the
   same pair of entities remain independently addressable with unique edge keys.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
import networkx as nx

from app.correlation.rules import EvidenceClass, RelationshipSemantics


class NodeType(str, Enum):
    """Supported graph node entity types.
    
    Strictly restricted to evidence entities. Prohibits person, criminal,
    or wallet owner entities.
    """

    IP = "IP"
    TRANSACTION = "TRANSACTION"
    ADDRESS = "ADDRESS"


class EdgeRelationshipType(str, Enum):
    """Supported graph edge relationship types matching Phase 4 correlation semantics."""

    NETWORK_OBSERVED_TRANSACTION = "NETWORK_OBSERVED_TRANSACTION"
    UNIFIED_OBSERVED_TRANSACTION = "UNIFIED_OBSERVED_TRANSACTION"
    TRANSACTION_INPUT_ADDRESS = "TRANSACTION_INPUT_ADDRESS"
    TRANSACTION_OUTPUT_ADDRESS = "TRANSACTION_OUTPUT_ADDRESS"
    NETWORK_DERIVED_ADDRESS = "NETWORK_DERIVED_ADDRESS"
    NETWORK_UNIFIED_MATCH = "NETWORK_UNIFIED_MATCH"


@dataclass(frozen=True)
class GraphNode:
    """Deterministic in-memory graph node representing an evidence entity."""

    node_id: str
    node_type: NodeType
    canonical_id: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    provenance_ids: List[int] = field(default_factory=list)


@dataclass(frozen=True)
class GraphEdge:
    """Deterministic in-memory graph edge representing an evidence relationship."""

    edge_id: str
    relationship_type: EdgeRelationshipType
    source_node_id: str
    target_node_id: str
    relationship_semantics: RelationshipSemantics
    evidence_class: EvidenceClass
    intermediate_entity_type: Optional[str] = None
    intermediate_entity_id: Optional[str] = None
    correlation_id: Optional[str] = None
    provenance_ids: List[int] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)
    disclaimer: Optional[str] = None


@dataclass
class EvidenceGraphProjection:
    """Complete analytical in-memory evidence graph projection."""

    graph: nx.MultiDiGraph
    canonical_hash: str
    node_counts: Dict[str, int]
    edge_counts: Dict[str, int]
    observed_edges_count: int
    derived_edges_count: int
