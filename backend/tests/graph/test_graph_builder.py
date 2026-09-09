"""Tests for EvidenceGraphBuilder in-memory MultiDiGraph projection.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import uuid
import networkx as nx
import pytest
from sqlalchemy.orm import Session

from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    RelationshipSemantics,
)
from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
    RecordProvenanceModel,
    UnifiedObservationModel,
)
from app.graph.builder import EvidenceGraphBuilder
from app.graph.models import EdgeRelationshipType, NodeType
from tests.graph.conftest import (
    seed_address,
    seed_base_file_and_run,
    seed_correlation_run,
    seed_network_observation,
    seed_provenance,
    seed_transaction,
)


def test_empty_database_yields_valid_empty_graph(clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder):
    """CRITICAL REQUIREMENT 7: Empty database must produce valid empty MultiDiGraph
    with zero fabricated nodes, zero fabricated edges, and a deterministic hash.
    """
    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    assert isinstance(graph, nx.MultiDiGraph)
    assert graph.number_of_nodes() == 0
    assert graph.number_of_edges() == 0
    assert projection.observed_edges_count == 0
    assert projection.derived_edges_count == 0
    assert len(projection.canonical_hash) == 64
    assert projection.node_counts == {"IP": 0, "TRANSACTION": 0, "ADDRESS": 0}


def test_graph_builder_creates_whitelisted_nodes_only(clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder):
    """CRITICAL REQUIREMENT 5: Only create IP, TRANSACTION, and ADDRESS nodes.
    Never create person, organization, owner, or criminal.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    now_dt = datetime.now(timezone.utc)

    # 1. Seed a transaction
    txid = "a" * 64
    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1500, timestamp=now_dt)

    # 2. Seed an address
    addr_str = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
    addr = seed_address(db_session, address=addr_str, address_type="P2PKH", timestamp=now_dt)

    # 3. Seed a network observation
    net_obs = seed_network_observation(
        db_session,
        fingerprint="f" * 64,
        source_observation_id="net_obs_1",
        src_ip="192.0.2.1",
        dst_ip="198.51.100.2",
        src_port=8333,
        dst_port=54321,
        txid=txid,
        timestamp=now_dt,
    )
    db_session.commit()

    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    # Assert only whitelisted node types exist
    allowed_types = {NodeType.IP.value, NodeType.TRANSACTION.value, NodeType.ADDRESS.value}
    for node_id, data in graph.nodes(data=True):
        assert data["node_type"] in allowed_types
        # Verify non-attribution disclaimer present
        assert "disclaimer" in data
        assert "owner" not in data
        assert "person" not in data
        assert "criminal" not in data

    assert graph.has_node(f"tx:{txid}")
    assert graph.has_node(f"address:{addr_str}")
    assert graph.has_node("ip:192.0.2.1")
    assert graph.has_node("ip:198.51.100.2")


def test_multidigraph_preserves_multiple_distinct_edges_between_same_endpoints(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that multiple distinct correlations between the same two endpoints
    are NOT collapsed into a single edge, but preserved as distinct MultiDiGraph edges.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    txid = "b" * 64
    addr_str = "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"

    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1000, timestamp=now_dt)
    addr = seed_address(db_session, address=addr_str, address_type="P2WPKH", timestamp=now_dt)
    db_session.flush()

    # Seed two distinct output correlations to the same address (e.g. vout 0 and vout 1)
    corr1 = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type=CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="transaction",
        source_entity_id=txid,
        target_entity_type="address",
        target_entity_id=addr_str,
        relationship_semantics=RelationshipSemantics.RECEIVED_TO_OUTPUT_ADDRESS.value,
        correlation_key="1" * 64,
        correlation_run_id=crun.id,
    )
    corr2 = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type=CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="transaction",
        source_entity_id=txid,
        target_entity_type="address",
        target_entity_id=addr_str,
        relationship_semantics=RelationshipSemantics.RECEIVED_TO_OUTPUT_ADDRESS.value,
        correlation_key="2" * 64,
        correlation_run_id=crun.id,
    )
    db_session.add_all([corr1, corr2])
    db_session.commit()

    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    src_node = f"tx:{txid}"
    tgt_node = f"address:{addr_str}"

    # Must have exactly 2 edges between src_node and tgt_node
    assert graph.number_of_edges(src_node, tgt_node) == 2
    edges = list(graph.edges(src_node, keys=True, data=True))
    assert len(edges) == 2
    edge_keys = {e[2] for e in edges}
    assert len(edge_keys) == 2  # Deterministic distinct edge keys
