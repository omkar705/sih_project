"""Dedicated tests for CRITICAL REQUIREMENT 2: Canonical Graph Serialization & SHA-256 Determinism.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Standard Phrasing:
"Deterministic canonical graph representation with SHA-256 and standard
cryptographic collision resistance."

Critical Invariants Enforced:
1. Identical PostgreSQL evidence/correlation state
       -> identical canonical graph representation
       -> identical SHA-256
2. Do NOT depend on Python dictionary insertion ordering.
3. Volatile operational execution metadata (graph_run UUID, timestamps, duration,
   status) is strictly excluded from the canonical graph representation.
4. Mutation of any legitimate graph attribute produces hash C != hash A.
"""

import copy
from datetime import datetime, timezone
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
)
from app.graph.builder import EvidenceGraphBuilder
from app.graph.canonical import canonicalize_and_hash_graph
from app.graph.service import EvidenceGraphService
from tests.graph.conftest import (
    seed_address,
    seed_base_file_and_run,
    seed_correlation_run,
    seed_network_observation,
    seed_provenance,
    seed_transaction,
)


def _seed_sample_evidence_state(session: Session):
    """Seed a representative cross-layer evidence state."""
    ev_file, ing_run = seed_base_file_and_run(session)
    crun = seed_correlation_run(session)
    now_dt = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)

    src_ip = "192.0.2.123"
    txid = "f" * 64
    addr_str = "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
    net_fp = "a" * 64

    tx = seed_transaction(session, txid=txid, fee_satoshis=1250, timestamp=now_dt)
    addr = seed_address(session, address=addr_str, address_type="P2WPKH", timestamp=now_dt)
    net_obs = seed_network_observation(
        session,
        fingerprint=net_fp,
        source_observation_id="net_probe_det",
        src_ip=src_ip,
        dst_ip="198.51.100.22",
        src_port=8333,
        dst_port=51234,
        txid=txid,
        timestamp=now_dt,
    )
    session.flush()

    corr_id = uuid.uuid4()
    corr = EvidenceCorrelationModel(
        correlation_id=corr_id,
        correlation_type=CorrelationType.NETWORK_TO_TRANSACTION.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net_fp,
        target_entity_type="transaction",
        target_entity_id=txid,
        relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX.value,
        correlation_key=hashlib.sha256(b"det_corr").hexdigest(),
        correlation_run_id=crun.id,
    )
    session.add(corr)
    session.commit()


def test_rebuild_from_identical_database_state_yields_identical_hash(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """CRITICAL REQUIREMENT 2:
    Build A from identical DB state -> hash A
    Build B from identical DB state -> hash B
    assert hash A == hash B.
    """
    _seed_sample_evidence_state(db_session)

    # Build A
    proj_a = graph_builder.build_projection(db_session)
    hash_a = proj_a.canonical_hash

    # Build B from identical state
    proj_b = graph_builder.build_projection(db_session)
    hash_b = proj_b.canonical_hash

    assert hash_a == hash_b
    assert len(hash_a) == 64


def test_modifying_graph_attribute_produces_distinct_hash(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that modifying a legitimate graph attribute produces hash C != hash A."""
    _seed_sample_evidence_state(db_session)

    proj_a = graph_builder.build_projection(db_session)
    hash_a = proj_a.canonical_hash

    # Clone graph and mutate a node attribute
    mutated_graph = copy.deepcopy(proj_a.graph)
    tx_node = f"tx:{'f' * 64}"
    mutated_graph.nodes[tx_node]["fee_satoshis"] = 999999

    _, hash_c = canonicalize_and_hash_graph(mutated_graph)
    assert hash_c != hash_a


def test_adding_edge_produces_distinct_hash(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that adding an edge changes the canonical hash."""
    _seed_sample_evidence_state(db_session)

    proj_a = graph_builder.build_projection(db_session)
    hash_a = proj_a.canonical_hash

    mutated_graph = copy.deepcopy(proj_a.graph)
    mutated_graph.add_edge(
        f"tx:{'f' * 64}",
        "address:bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4",
        key="extra_edge",
        edge_id="extra_edge",
        relationship_type="TRANSACTION_OUTPUT_ADDRESS",
        evidence_class="OBSERVED",
    )

    _, hash_d = canonicalize_and_hash_graph(mutated_graph)
    assert hash_d != hash_a


def test_volatile_execution_metadata_excluded_from_canonical_hash(
    clean_db, db_session: Session, graph_service: EvidenceGraphService
):
    """CRITICAL REQUIREMENT 2:
    The canonical graph hash MUST represent graph content only.
    Do NOT include volatile execution metadata such as graph_run UUID, started_at,
    completed_at, duration_ms, run status, transient error messages.
    """
    _seed_sample_evidence_state(db_session)

    # Run 1 via service (creates graph_run 1 with unique UUID and timestamps)
    proj_1, run_1 = graph_service.build_and_validate_projection(db_session)

    # Run 2 via service (creates graph_run 2 with different UUID and timestamps)
    proj_2, run_2 = graph_service.build_and_validate_projection(db_session)

    assert run_1.id != run_2.id
    assert run_1.started_at != run_2.started_at
    # Despite different execution metadata, canonical graph hashes MUST match 100%
    assert proj_1.canonical_hash == proj_2.canonical_hash
    assert run_1.canonical_graph_hash == run_2.canonical_graph_hash
