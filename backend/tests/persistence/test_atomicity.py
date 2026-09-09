"""Tests validating transactional atomicity and anti-mutation of pre-existing evidence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import BlockchainTransactionModel
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import CanonicalTransaction
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_failed_run_atomicity_and_rollback(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that if a database error occurs during an ingestion run,
    the entire run rolls back atomically, leaving pre-existing evidence completely untouched.
    """
    # 1. Ingest Batch 1 (Valid initial evidence)
    tx1 = CanonicalTransaction(
        txid="1111111111111111111111111111111111111111111111111111111111111111",
        timestamp="2026-03-01T10:00:00Z",
        fee=0.0001,
        fee_satoshis=10000,
        total_input=0.0101,
        total_input_satoshis=1010000,
        total_output=0.01,
        total_output_satoshis=1000000,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="11" * 32,
            source_file_name="batch1.csv",
            source_record_index=1,
            source_record_hash="aa" * 32,
        ),
    )
    res1 = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="11111111-1111-1111-1111-111111111111",
            source_file_path="batch1.csv",
            source_file_sha256="11" * 32,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="transaction",
            started_at="2026-03-01T10:00:00Z",
            completed_at="2026-03-01T10:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash1",
        ),
        valid_records=[tx1],
        quarantined_records=[],
    )
    persistence_service.persist_ingestion_result(db_session, res1)
    db_session.commit()

    initial_tx_count = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    assert initial_tx_count == 1

    # 2. Attempt to persist Batch 2 with a simulated fatal error mid-transaction
    try:
        tx2 = CanonicalTransaction(
            txid="2222222222222222222222222222222222222222222222222222222222222222",
            timestamp="2026-03-01T11:00:00Z",
            fee=0.0001,
            fee_satoshis=10000,
            total_input=0.0101,
            total_input_satoshis=1010000,
            total_output=0.01,
            total_output_satoshis=1000000,
            input_count=1,
            output_count=1,
            script_type="P2WPKH",
            provenance=RecordProvenance(
                source_file_sha256="22" * 32,
                source_file_name="batch2.csv",
                source_record_index=1,
                source_record_hash="bb" * 32,
            ),
        )
        res2 = IngestionResult(
            manifest=IngestionRunManifest(
                run_id="22222222-2222-2222-2222-222222222222",
                source_file_path="batch2.csv",
                source_file_sha256="22" * 32,
                source_file_size_bytes=100,
                source_format="csv",
                detected_schema="transaction",
                started_at="2026-03-01T11:00:00Z",
                completed_at="2026-03-01T11:00:01Z",
                duration_ms=10.0,
                total_records=1,
                valid_records=1,
                quarantined_records=0,
                duplicate_records=0,
                status="SUCCESS",
                canonical_dataset_hash="hash2",
            ),
            valid_records=[tx2],
            quarantined_records=[],
        )
        persistence_service.persist_ingestion_result(db_session, res2)
        # Simulate unexpected failure before commit
        raise RuntimeError("Simulated unhandled pipeline crash!")
    except RuntimeError:
        db_session.rollback()

    # Core Assertions:
    # 1. Total count is STILL 1
    post_failure_count = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    assert post_failure_count == 1

    # 2. tx2 was NOT persisted
    tx2_in_db = db_session.get(BlockchainTransactionModel, "2222222222222222222222222222222222222222222222222222222222222222")
    assert tx2_in_db is None

    # 3. Pre-existing tx1 was untouched
    tx1_in_db = db_session.get(BlockchainTransactionModel, "1111111111111111111111111111111111111111111111111111111111111111")
    assert tx1_in_db is not None
