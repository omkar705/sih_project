"""Dedicated tests for CRITICAL REQUIREMENT 6: Source Immutability and Offline Safety.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants Enforced:
1. Graph construction must be read-only against Phase 3 and Phase 4 evidence.
2. Pre/post parity for row counts and content hashes across all 15 source evidence tables.
3. The graph engine must not silently alter source records.
4. Strict offline operation.
"""

from datetime import datetime, timezone
import hashlib
import uuid
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    RelationshipSemantics,
)
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceConflictModel,
    EvidenceCorrelationModel,
    EvidenceFileModel,
    GraphRunModel,
    IngestionRunModel,
    NetworkObservationModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from app.graph.builder import EvidenceGraphBuilder
from app.graph.service import EvidenceGraphService
from tests.graph.conftest import (
    seed_address,
    seed_base_file_and_run,
    seed_correlation_run,
    seed_network_observation,
    seed_provenance,
    seed_transaction,
)

SOURCE_TABLES = [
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
    "correlation_runs",
    "evidence_correlations",
    "correlation_evidence_links",
]


def test_source_evidence_immutability_across_projection(
    clean_db, db_session: Session, graph_service: EvidenceGraphService
):
    """CRITICAL REQUIREMENT 6:
    Graph construction must be read-only against Phase 3 and Phase 4 evidence.
    Verify pre/post parity for row counts and content hashes across all 15 source tables.
    The graph engine must not silently alter source records.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    txid = "8" * 64
    addr_str = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
    net_fp = "9" * 64

    # Seed source records
    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1500, timestamp=now_dt)
    addr = seed_address(db_session, address=addr_str, address_type="P2PKH", timestamp=now_dt, tx_count=1)
    net_obs = seed_network_observation(
        db_session,
        fingerprint=net_fp,
        source_observation_id="net_probe_imm",
        src_ip="192.0.2.111",
        dst_ip="198.51.100.222",
        src_port=8333,
        dst_port=50000,
        txid=txid,
        timestamp=now_dt,
    )
    db_session.flush()

    prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    corr = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type=CorrelationType.NETWORK_TO_TRANSACTION.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net_fp,
        target_entity_type="transaction",
        target_entity_id=txid,
        relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX.value,
        correlation_key=hashlib.sha256(b"imm_corr").hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add(corr)
    db_session.flush()

    link = CorrelationEvidenceLinkModel(
        correlation_id=corr.correlation_id,
        record_provenance_id=prov.id,
        role="SOURCE_EVIDENCE",
    )
    db_session.add(link)
    db_session.commit()

    # Capture pre-projection row counts for all 15 source tables
    pre_counts = {}
    for t in SOURCE_TABLES:
        cnt = db_session.execute(text(f"SELECT COUNT(*) FROM {t};")).scalar()
        pre_counts[t] = cnt

    # Capture content hashes for verified rows
    pre_tx_hash = tx.canonical_content_hash
    pre_net_hash = net_obs.canonical_content_hash
    pre_addr_type = addr.address_type
    pre_addr_count = addr.tx_count
    pre_corr_key = corr.correlation_key

    # Execute graph projection and validation
    projection, graph_run = graph_service.build_and_validate_projection(db_session)
    assert graph_run.status == "SUCCESS"

    # Capture post-projection row counts for all 15 source tables
    post_counts = {}
    for t in SOURCE_TABLES:
        cnt = db_session.execute(text(f"SELECT COUNT(*) FROM {t};")).scalar()
        post_counts[t] = cnt

    # Invariant: All 15 source table row counts MUST be 100% identical pre and post
    assert pre_counts == post_counts, f"Source evidence row counts mutated: {pre_counts} vs {post_counts}"

    # Verify content immutability
    db_session.refresh(tx)
    db_session.refresh(net_obs)
    db_session.refresh(addr)
    db_session.refresh(corr)

    assert tx.canonical_content_hash == pre_tx_hash
    assert net_obs.canonical_content_hash == pre_net_hash
    assert addr.address_type == pre_addr_type
    assert addr.tx_count == pre_addr_count
    assert corr.correlation_key == pre_corr_key

    # Only graph_runs table should have exactly 1 record added
    graph_runs_count = db_session.execute(text("SELECT COUNT(*) FROM graph_runs;")).scalar()
    assert graph_runs_count == 1


def test_strict_offline_mode_enforced():
    """Verify that the platform enforces strict offline mode without remote network dependencies."""
    settings = get_settings()
    assert settings.OFFLINE_MODE_STRICT is True
