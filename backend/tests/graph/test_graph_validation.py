"""Tests for EvidenceGraphValidator 10-point integrity matrix.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import networkx as nx
import pytest

from app.correlation.rules import EvidenceClass, RelationshipSemantics
from app.graph.models import EdgeRelationshipType, NodeType
from app.graph.validation import EvidenceGraphValidator, GraphValidationError


def _build_minimal_valid_graph() -> nx.MultiDiGraph:
    """Helper to construct a valid minimal MultiDiGraph."""
    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1", node_id="ip:192.0.2.1", node_type="IP", canonical_id="192.0.2.1")
    g.add_node(f"tx:{'a' * 64}", node_id=f"tx:{'a' * 64}", node_type="TRANSACTION", canonical_id='a' * 64)
    g.add_edge(
        "ip:192.0.2.1",
        f"tx:{'a' * 64}",
        key="edge_1",
        edge_id="edge_1",
        relationship_type=EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value,
        relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        correlation_id="corr-1",
    )
    return g


def test_valid_graph_passes_validation(graph_validator: EvidenceGraphValidator):
    """Verify that a compliant graph projection passes validation without errors."""
    g = _build_minimal_valid_graph()
    report = graph_validator.validate(g, raise_on_error=True)
    assert report.is_valid is True
    assert len(report.errors) == 0


def test_validator_rejects_prohibited_node_types(graph_validator: EvidenceGraphValidator):
    """Verify that nodes with fabricated entity types (person, wallet_owner, etc.) are rejected."""
    g = _build_minimal_valid_graph()
    g.add_node("person:alice", node_id="person:alice", node_type="PERSON", canonical_id="alice")

    with pytest.raises(GraphValidationError, match="invalid node_type 'PERSON'"):
        graph_validator.validate(g, raise_on_error=True)


def test_validator_rejects_prohibited_attribution_attributes(graph_validator: EvidenceGraphValidator):
    """Verify that attributes suggesting guilt, person identity, or risk scoring are rejected."""
    g = _build_minimal_valid_graph()
    # Add prohibited attribute on a node
    g.nodes["ip:192.0.2.1"]["is_criminal"] = True

    with pytest.raises(GraphValidationError, match="prohibited attribution attribute 'is_criminal'"):
        graph_validator.validate(g, raise_on_error=True)

    # Clean node and test on edge
    del g.nodes["ip:192.0.2.1"]["is_criminal"]
    edge_data = list(g.edges(data=True))[0][2]
    edge_data["risk_score"] = 0.95

    with pytest.raises(GraphValidationError, match="prohibited attribution attribute 'risk_score'"):
        graph_validator.validate(g, raise_on_error=True)


def test_validator_rejects_invalid_endpoint_pair_types(graph_validator: EvidenceGraphValidator):
    """Verify that edges connecting invalid endpoint types fail validation."""
    g = _build_minimal_valid_graph()
    g.add_node("address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", node_id="address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", node_type="ADDRESS", canonical_id="1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")

    # Connect Address -> IP with NETWORK_OBSERVED_TRANSACTION (expected IP -> TRANSACTION)
    g.add_edge(
        "address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
        "ip:192.0.2.1",
        key="invalid_edge",
        relationship_type=EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value,
        evidence_class=EvidenceClass.OBSERVED.value,
    )

    with pytest.raises(GraphValidationError, match="has endpoint types"):
        graph_validator.validate(g, raise_on_error=True)


def test_validator_rejects_derived_edge_missing_intermediate_txid(graph_validator: EvidenceGraphValidator):
    """Verify that NETWORK_DERIVED_ADDRESS without intermediate 64-char TXID is rejected."""
    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1", node_id="ip:192.0.2.1", node_type="IP", canonical_id="192.0.2.1")
    g.add_node("address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", node_id="address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", node_type="ADDRESS", canonical_id="1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")

    g.add_edge(
        "ip:192.0.2.1",
        "address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
        key="derived_edge",
        relationship_type=EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value,
        evidence_class=EvidenceClass.DERIVED.value,
        intermediate_entity_type="transaction",
        intermediate_entity_id=None,  # Missing!
    )

    with pytest.raises(GraphValidationError, match="missing valid 64-char intermediate transaction TXID"):
        graph_validator.validate(g, raise_on_error=True)


def test_validator_rejects_network_unified_match_missing_mandatory_disclaimer(graph_validator: EvidenceGraphValidator):
    """Verify that NETWORK_UNIFIED_MATCH missing non-intrinsic disclaimer fails validation."""
    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1", node_id="ip:192.0.2.1", node_type="IP", canonical_id="192.0.2.1")
    g.add_node("ip:198.51.100.2", node_id="ip:198.51.100.2", node_type="IP", canonical_id="198.51.100.2")

    g.add_edge(
        "ip:192.0.2.1",
        "ip:198.51.100.2",
        key="match_edge",
        relationship_type=EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        network_observation_fingerprint="1" * 64,
        unified_observation_id="uni-1",
        correlation_id="corr-1",
        exact_match_context={
            "txid": "a" * 64,
            "src_ip": "192.0.2.1",
            "dst_ip": "198.51.100.2",
            "src_port": 8333,
            "dst_port": 50000,
            "timestamp": "2026-09-09T12:00:00Z",
        },
        disclaimer="Generic match.",  # Missing non-intrinsic wording!
    )

    with pytest.raises(GraphValidationError, match="missing mandatory non-intrinsic disclaimer"):
        graph_validator.validate(g, raise_on_error=True)
