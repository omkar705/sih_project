"""Phase 5: Entity Resolution & Evidence Graph Engine package.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.graph.builder import EvidenceGraphBuilder
from app.graph.canonical import canonicalize_and_hash_graph
from app.graph.models import (
    EdgeRelationshipType,
    EvidenceGraphProjection,
    GraphEdge,
    GraphNode,
    NodeType,
)
from app.graph.repository import GraphRepository
from app.graph.resolver import (
    generate_edge_id,
    generate_node_id,
    normalize_canonical_address,
    normalize_canonical_ip,
    normalize_canonical_txid,
    parse_node_id,
)
from app.graph.schemas import (
    GraphBuildRequest,
    GraphBuildSummary,
    GraphEdgeSummary,
    GraphNodeSummary,
)
from app.graph.service import EvidenceGraphService
from app.graph.validation import (
    EvidenceGraphValidator,
    GraphValidationError,
    ValidationReport,
)

__all__ = [
    "NodeType",
    "EdgeRelationshipType",
    "GraphNode",
    "GraphEdge",
    "EvidenceGraphProjection",
    "EvidenceGraphBuilder",
    "EvidenceGraphValidator",
    "GraphValidationError",
    "ValidationReport",
    "EvidenceGraphService",
    "GraphRepository",
    "GraphBuildRequest",
    "GraphBuildSummary",
    "GraphNodeSummary",
    "GraphEdgeSummary",
    "generate_node_id",
    "generate_edge_id",
    "normalize_canonical_ip",
    "normalize_canonical_txid",
    "normalize_canonical_address",
    "parse_node_id",
    "canonicalize_and_hash_graph",
]
