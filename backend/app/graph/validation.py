"""Validation matrix and integrity verification for Phase 5 Evidence Graph.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants Enforced:
1. Strict Node Entity Whitelist: Only IP, TRANSACTION, ADDRESS.
   Zero fabricated entities (person, wallet owner, criminal, organization).
2. Strict Attribute Whitelist / Prohibited Field Ban:
   Prohibits fields suggesting guilt, legal culpability, person identification,
   wallet ownership, or heuristic clustering.
3. Valid Edge Relationship Whitelist: Strictly 6 supported relationship types.
4. Endpoint Existence & Valid Endpoint Pair Types:
   Every edge connects two existing nodes whose types match the relationship contract.
5. Strict Evidence Class Partition:
   - DERIVED for NETWORK_DERIVED_ADDRESS (intermediate TXID required).
   - OBSERVED for direct observation and UTXO relationships.
6. Observation-Level Traceability on NETWORK_UNIFIED_MATCH:
   Validates network observation fingerprint, unified observation ID, supporting
   correlation ID, 6-field exact match context, and explicit disclaimer.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import networkx as nx

from app.correlation.rules import EvidenceClass
from app.graph.models import EdgeRelationshipType, NodeType
from app.graph.resolver import parse_node_id

PROHIBITED_ATTRIBUTES = frozenset({
    "is_criminal",
    "criminal",
    "wallet_owner",
    "owner",
    "person_name",
    "person_id",
    "confidence_score",
    "risk_score",
    "cluster_id",
    "suspect",
    "syndicate",
    "identity",
})

EXPECTED_ENDPOINT_TYPES = {
    EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value: (NodeType.IP.value, NodeType.TRANSACTION.value),
    EdgeRelationshipType.UNIFIED_OBSERVED_TRANSACTION.value: (NodeType.IP.value, NodeType.TRANSACTION.value),
    EdgeRelationshipType.TRANSACTION_INPUT_ADDRESS.value: (NodeType.TRANSACTION.value, NodeType.ADDRESS.value),
    EdgeRelationshipType.TRANSACTION_OUTPUT_ADDRESS.value: (NodeType.TRANSACTION.value, NodeType.ADDRESS.value),
    EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value: (NodeType.IP.value, NodeType.ADDRESS.value),
    EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value: (NodeType.IP.value, NodeType.IP.value),
}


class GraphValidationError(Exception):
    """Raised when an evidence graph projection fails structural or forensic validation."""
    pass


@dataclass
class ValidationReport:
    """Detailed results of graph projection validation."""

    is_valid: bool
    total_nodes_checked: int
    total_edges_checked: int
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "total_nodes_checked": self.total_nodes_checked,
            "total_edges_checked": self.total_edges_checked,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "errors": self.errors,
            "warnings": self.warnings,
        }


class EvidenceGraphValidator:
    """Performs rigorous multi-point verification on in-memory evidence graph projections."""

    def validate(self, graph: nx.MultiDiGraph, raise_on_error: bool = True) -> ValidationReport:
        """Execute the complete validation suite against the graph projection."""
        errors: List[str] = []
        warnings: List[str] = []

        # 1. Validate Nodes
        for node_id, data in graph.nodes(data=True):
            self._validate_node(node_id, data, errors)

        # 2. Validate Edges
        for u, v, key, data in graph.edges(keys=True, data=True):
            self._validate_edge(graph, u, v, key, data, errors)

        is_valid = len(errors) == 0
        report = ValidationReport(
            is_valid=is_valid,
            total_nodes_checked=graph.number_of_nodes(),
            total_edges_checked=graph.number_of_edges(),
            errors=errors,
            warnings=warnings,
        )

        if not is_valid and raise_on_error:
            raise GraphValidationError(
                f"Evidence graph projection validation failed with {len(errors)} error(s): "
                f"{'; '.join(errors[:5])}"
            )

        return report

    def _validate_node(self, node_id: str, data: Dict[str, Any], errors: List[str]) -> None:
        """Validate an individual node for type, identity, and prohibited attributes."""
        # Check node type
        node_type = data.get("node_type")
        valid_types = {t.value for t in NodeType}
        if node_type not in valid_types:
            errors.append(
                f"Node '{node_id}' has invalid node_type '{node_type}'. Must be one of {valid_types}."
            )
            return

        # Check prohibited attributes
        for key in data.keys():
            if key.lower() in PROHIBITED_ATTRIBUTES:
                errors.append(
                    f"Node '{node_id}' contains prohibited attribution attribute '{key}'."
                )

        # Check deterministic node_id format
        try:
            parsed_type, canonical_id = parse_node_id(node_id)
            if parsed_type.value != node_type:
                errors.append(
                    f"Node '{node_id}' prefix '{parsed_type.value}' does not match node_type '{node_type}'."
                )
        except Exception as e:
            errors.append(f"Node '{node_id}' has malformed node_id format: {e}")

    def _validate_edge(
        self,
        graph: nx.MultiDiGraph,
        u: str,
        v: str,
        key: Any,
        data: Dict[str, Any],
        errors: List[str],
    ) -> None:
        """Validate an individual edge for endpoints, relationship type, evidence class, and semantics."""
        # 1. Endpoint existence
        if u not in graph:
            errors.append(f"Edge source node '{u}' does not exist in graph.")
            return
        if v not in graph:
            errors.append(f"Edge target node '{v}' does not exist in graph.")
            return

        u_type = graph.nodes[u].get("node_type")
        v_type = graph.nodes[v].get("node_type")

        # 2. Relationship type whitelist
        rel_type = data.get("relationship_type")
        valid_rel_types = {r.value for r in EdgeRelationshipType}
        if rel_type not in valid_rel_types:
            errors.append(
                f"Edge ({u} -> {v}) has invalid relationship_type '{rel_type}'. Must be one of {valid_rel_types}."
            )
            return

        # 3. Endpoint type pair contract
        expected_src, expected_tgt = EXPECTED_ENDPOINT_TYPES[rel_type]
        if u_type != expected_src or v_type != expected_tgt:
            errors.append(
                f"Edge '{rel_type}' ({u} -> {v}) has endpoint types ({u_type}, {v_type}), "
                f"expected ({expected_src}, {expected_tgt})."
            )

        # 4. Evidence class partition
        ev_class = data.get("evidence_class")
        if rel_type == EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value:
            if ev_class != EvidenceClass.DERIVED.value:
                errors.append(
                    f"Derived edge ({u} -> {v}) must have evidence_class='DERIVED', got '{ev_class}'."
                )
            # Intermediate transaction TXID required
            inter_id = data.get("intermediate_entity_id") or data.get("intermediate_txid")
            if not inter_id or len(str(inter_id).strip()) != 64:
                errors.append(
                    f"Derived edge ({u} -> {v}) missing valid 64-char intermediate transaction TXID."
                )
        else:
            if ev_class != EvidenceClass.OBSERVED.value:
                errors.append(
                    f"Observed edge '{rel_type}' ({u} -> {v}) must have evidence_class='OBSERVED', got '{ev_class}'."
                )

        # 5. Prohibited attributes on edges
        for key_name in data.keys():
            if key_name.lower() in PROHIBITED_ATTRIBUTES:
                errors.append(
                    f"Edge ({u} -> {v}) contains prohibited attribution attribute '{key_name}'."
                )

        # 6. Specific validation for NETWORK_UNIFIED_MATCH (Critical Requirement 1)
        if rel_type == EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value:
            if not data.get("network_observation_fingerprint"):
                errors.append(
                    f"NETWORK_UNIFIED_MATCH edge ({u} -> {v}) missing network_observation_fingerprint."
                )
            if not data.get("unified_observation_id"):
                errors.append(
                    f"NETWORK_UNIFIED_MATCH edge ({u} -> {v}) missing unified_observation_id."
                )
            if not data.get("correlation_id"):
                errors.append(
                    f"NETWORK_UNIFIED_MATCH edge ({u} -> {v}) missing supporting correlation_id."
                )
            match_ctx = data.get("exact_match_context")
            if not isinstance(match_ctx, dict):
                errors.append(
                    f"NETWORK_UNIFIED_MATCH edge ({u} -> {v}) missing exact_match_context dictionary."
                )
            else:
                required_keys = {"txid", "src_ip", "dst_ip", "src_port", "dst_port", "timestamp"}
                missing_keys = required_keys - set(match_ctx.keys())
                if missing_keys:
                    errors.append(
                        f"NETWORK_UNIFIED_MATCH edge exact_match_context missing required fields: {missing_keys}."
                    )
            disclaimer = data.get("disclaimer")
            if not disclaimer or "does not imply an intrinsic IP-to-IP relationship" not in disclaimer.lower():
                errors.append(
                    f"NETWORK_UNIFIED_MATCH edge ({u} -> {v}) missing mandatory non-intrinsic disclaimer."
                )
