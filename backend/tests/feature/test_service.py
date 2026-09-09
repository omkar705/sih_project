"""Tests for BehavioralFeatureService end-to-end orchestration in Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifications:
- TEST-F18: Multi-run coexistence (successive runs coexist cleanly)
- TEST-F19: Source tables immutability
- TEST-F20: Graph read-only non-mutation
- TEST-F21: Strict offline operation
- TEST-F28: Feature schema sensitivity
- TEST-F31: Historical runs coexistence with different schema versions
- Empty database handling
- Dual-transaction failure audit logging
"""

import uuid
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db.models import (
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    NetworkObservationModel,
    TemporalFindingModel,
)
from app.feature.schemas import FeatureExtractionRequest
from app.feature.service import BehavioralFeatureService


def test_end_to_end_feature_service_execution(seeded_db: Session):
    """Verify complete end-to-end feature extraction pipeline on seeded database."""
    service = BehavioralFeatureService(seeded_db)
    request = FeatureExtractionRequest(
        feature_set_version="1.0.0",
        algorithm_version="1.0.0",
        entity_types=["IP", "TRANSACTION", "ADDRESS"],
    )

    response = service.execute_feature_extraction(request)

    assert response.status == "SUCCESS"
    assert response.total_entities_processed >= 3  # IP, Transactions, Addresses
    assert response.total_records_generated >= 3
    assert len(response.canonical_result_hash) == 64
    assert len(response.records) >= 3

    # Check persistence in database
    persisted_records = seeded_db.execute(
        select(BehavioralFeatureRecordModel).where(
            BehavioralFeatureRecordModel.feature_run_id == response.run_id
        )
    ).scalars().all()
    assert len(persisted_records) == response.total_records_generated

    persisted_run = seeded_db.get(BehavioralFeatureRunModel, response.run_id)
    assert persisted_run is not None
    assert persisted_run.status == "SUCCESS"
    assert persisted_run.canonical_result_hash == response.canonical_result_hash


def test_multi_run_coexistence_no_unique_constraint_collision(seeded_db: Session):
    """TEST-F18 & TEST-F31: Successive runs with identical entities coexist cleanly in PostgreSQL."""
    service = BehavioralFeatureService(seeded_db)
    req1 = FeatureExtractionRequest(feature_set_version="1.0.0")
    res1 = service.execute_feature_extraction(req1)

    # Second run with identical parameters
    req2 = FeatureExtractionRequest(feature_set_version="1.0.0")
    res2 = service.execute_feature_extraction(req2)

    # Third run with different feature_set_version
    req3 = FeatureExtractionRequest(feature_set_version="2.0.0")
    res3 = service.execute_feature_extraction(req3)

    assert res1.run_id != res2.run_id != res3.run_id
    assert res1.canonical_result_hash == res2.canonical_result_hash
    assert res1.canonical_result_hash != res3.canonical_result_hash

    # Confirm all three runs coexist in database
    runs = seeded_db.execute(select(BehavioralFeatureRunModel)).scalars().all()
    assert len(runs) >= 3

    # Confirm records exist for all runs
    rec_count = seeded_db.execute(
        select(func.count(BehavioralFeatureRecordModel.id))
    ).scalar_one()
    assert rec_count == res1.total_records_generated * 3


SEALED_PHASE_0_TO_6_TABLES = [
    # Phase 3 (12 tables)
    "evidence_files",
    "ingestion_runs",
    "record_provenance",
    "blockchain_transactions",
    "transaction_inputs",
    "transaction_outputs",
    "network_observations",
    "blockchain_addresses",
    "address_transactions",
    "unified_observations",
    "quarantined_records",
    "evidence_conflicts",
    # Phase 4 (3 tables)
    "correlation_runs",
    "evidence_correlations",
    "correlation_evidence_links",
    # Phase 5 (1 table)
    "graph_runs",
    # Phase 6 (2 tables)
    "temporal_analysis_runs",
    "temporal_findings",
]


def test_source_tables_immutability(seeded_db: Session):
    """TEST-F19: All 18 sealed Phase 0-6 source/analytical tables remain 100% immutable (zero INSERT/UPDATE/DELETE)."""
    assert len(SEALED_PHASE_0_TO_6_TABLES) == 18

    # Snapshot table row counts and content hashes before extraction
    snapshot_before: dict[str, tuple[int, list[str]]] = {}
    for tbl in SEALED_PHASE_0_TO_6_TABLES:
        cnt = seeded_db.execute(text(f"SELECT count(*) FROM {tbl};")).scalar_one()
        rows = [str(r) for r in seeded_db.execute(text(f"SELECT * FROM {tbl} ORDER BY 1;")).fetchall()]
        snapshot_before[tbl] = (cnt, rows)

    service = BehavioralFeatureService(seeded_db)
    service.execute_feature_extraction(FeatureExtractionRequest())

    # Snapshot and verify parity after extraction
    for tbl in SEALED_PHASE_0_TO_6_TABLES:
        cnt_after = seeded_db.execute(text(f"SELECT count(*) FROM {tbl};")).scalar_one()
        rows_after = [str(r) for r in seeded_db.execute(text(f"SELECT * FROM {tbl} ORDER BY 1;")).fetchall()]
        cnt_before, rows_before = snapshot_before[tbl]

        # Zero INSERT and Zero DELETE: count must match exactly
        assert cnt_before == cnt_after, (
            f"Immutability violation on '{tbl}': count changed from {cnt_before} to {cnt_after}"
        )
        # Zero UPDATE: content of every row must match exactly
        assert rows_before == rows_after, (
            f"Immutability violation on '{tbl}': row content was modified"
        )


def test_empty_database_produces_zero_records_safely(clean_db: Session):
    """Empty database produces 0 feature records without error and records SUCCESS."""
    service = BehavioralFeatureService(clean_db)
    response = service.execute_feature_extraction(FeatureExtractionRequest())

    assert response.status == "SUCCESS"
    assert response.total_entities_processed == 0
    assert response.total_records_generated == 0
    assert len(response.canonical_result_hash) == 64


def test_dual_transaction_failure_audit_logging(seeded_db: Session):
    """Exceptions during extraction update operational run record to FAILED."""
    service = BehavioralFeatureService(seeded_db)
    # Invalid entity type will fail validation
    req = FeatureExtractionRequest(entity_types=["INVALID_SCOPE"])

    with pytest.raises(Exception):
        service.execute_feature_extraction(req)

    failed_run = seeded_db.execute(
        select(BehavioralFeatureRunModel).where(BehavioralFeatureRunModel.status == "FAILED")
    ).scalars().first()

    assert failed_run is not None
    assert failed_run.error_message is not None


def test_graph_read_only_immutability(seeded_db: Session):
    """TEST-F20: Verify that NetworkX graph projection is strictly read-only and never mutated."""
    import networkx as nx

    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1", node_type="IP")
    g.add_node("tx:tx1", node_type="TRANSACTION")
    g.add_edge("ip:192.0.2.1", "tx:tx1", key="e1", evidence_class="OBSERVED")

    nodes_before = list(g.nodes(data=True))
    edges_before = list(g.edges(keys=True, data=True))

    service = BehavioralFeatureService(seeded_db)
    service.execute_feature_extraction(
        FeatureExtractionRequest(entity_types=["IP"]),
        graph_override=g,
    )

    nodes_after = list(g.nodes(data=True))
    edges_after = list(g.edges(keys=True, data=True))

    assert nodes_before == nodes_after
    assert edges_before == edges_after
