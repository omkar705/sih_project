"""Tests validating non-destructive conflict safety and content-hash comparison gates.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BlockchainTransactionModel,
    EvidenceConflictModel,
    IngestionRunModel,
    RecordProvenanceModel,
)
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import CanonicalTransaction
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_txid_content_conflict_quarantine_and_safety(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that when an existing TXID arrives with materially conflicting canonical content:
    1. The existing database record is NOT silently overwritten.
    2. The conflict is NOT silently discarded.
    3. An evidence_conflicts audit record is created.
    4. Provenance is preserved for both evidence sources.
    5. Ingestion run status is flagged as PARTIAL_SUCCESS.
    """
    target_txid = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"

    # 1. Ingest original transaction (fee = 5,000 sats, output = 100,000 sats)
    tx_orig = CanonicalTransaction(
        txid=target_txid,
        timestamp="2026-03-01T12:00:00Z",
        fee=0.00005,
        fee_satoshis=5000,
        total_input=0.00105,
        total_input_satoshis=105000,
        total_output=0.00100,
        total_output_satoshis=100000,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="11" * 32,
            source_file_name="original_evidence.csv",
            source_record_index=1,
            source_record_hash="aa" * 32,
        ),
    )
    res_orig = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="11111111-1111-1111-1111-111111111111",
            source_file_path="original_evidence.csv",
            source_file_sha256="11" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="orig_hash",
        ),
        valid_records=[tx_orig],
        quarantined_records=[],
    )
    rep_orig = persistence_service.persist_ingestion_result(db_session, res_orig)
    db_session.commit()

    assert rep_orig.conflict_records == 0
    assert rep_orig.status == "SUCCESS"

    # Verify original transaction state
    db_tx = db_session.get(BlockchainTransactionModel, target_txid)
    assert db_tx.fee_satoshis == 5000
    assert db_tx.total_output_satoshis == 100000

    # 2. Ingest conflicting transaction with SAME TXID but different fee and total_output
    tx_conflicting = CanonicalTransaction(
        txid=target_txid,
        timestamp="2026-03-01T12:00:00Z",
        fee=0.00050,  # 50,000 sats (conflicting)
        fee_satoshis=50000,
        total_input=0.00550,
        total_input_satoshis=550000,
        total_output=0.00500,  # 500,000 sats (conflicting)
        total_output_satoshis=500000,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="22" * 32,
            source_file_name="tampered_evidence.csv",
            source_record_index=5,
            source_record_hash="bb" * 32,
        ),
    )
    res_conflicting = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="22222222-2222-2222-2222-222222222222",
            source_file_path="tampered_evidence.csv",
            source_file_sha256="22" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction",
            started_at="2026-03-01T13:00:00Z",
            completed_at="2026-03-01T13:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="conflicting_hash",
        ),
        valid_records=[tx_conflicting],
        quarantined_records=[],
    )
    rep_conflicting = persistence_service.persist_ingestion_result(db_session, res_conflicting)
    db_session.commit()

    # Core Assertions:
    # 1. Existing record MUST NOT have changed!
    db_tx_after = db_session.get(BlockchainTransactionModel, target_txid)
    assert db_tx_after.fee_satoshis == 5000
    assert db_tx_after.total_output_satoshis == 100000

    # 2. Conflict logged in evidence_conflicts
    conflict_stmt = select(EvidenceConflictModel).where(EvidenceConflictModel.entity_id == target_txid)
    conflicts = list(db_session.execute(conflict_stmt).scalars())
    assert len(conflicts) == 1
    c = conflicts[0]
    assert c.entity_type == "transaction"
    assert c.existing_content_hash == tx_orig.compute_canonical_hash()
    assert c.conflicting_content_hash == tx_conflicting.compute_canonical_hash()
    assert c.conflicting_evidence_file_id == rep_conflicting.evidence_file_id

    # 3. Provenance preserved for BOTH sources
    prov_stmt = select(RecordProvenanceModel).where(RecordProvenanceModel.entity_id == target_txid)
    provenances = list(db_session.execute(prov_stmt).scalars())
    assert len(provenances) == 2
    sources = {p.source_record_index for p in provenances}
    assert sources == {1, 5}

    # 4. Status reflects partial success
    assert rep_conflicting.conflict_records == 1
    assert rep_conflicting.status == "PARTIAL_SUCCESS"
