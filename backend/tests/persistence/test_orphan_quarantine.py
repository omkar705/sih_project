"""Tests verifying parent-first persistence and orphan child record quarantine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Never fabricate blockchain_transactions rows merely to satisfy foreign keys.
2. Orphan inputs and outputs whose parent TXID does not exist in blockchain_transactions
   are quarantined with error_code='ORPHAN_CHILD_RECORD'.
3. Zero rows in blockchain_transactions ever have canonical_content_hash starting with 'STUB_'.
4. Ingestion runs with orphan records preserve forensic traceability and update status appropriately.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BlockchainTransactionModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import (
    CanonicalTransaction,
    CanonicalTransactionInput,
    CanonicalTransactionOutput,
)
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_orphan_input_quarantined_without_creating_stub(
    clean_db, db_session: Session, persistence_service: EvidencePersistenceService
):
    """Verify that an input referencing a non-existent TXID:
    1. Does NOT create a synthetic transaction stub.
    2. Quarantines the input record with ORPHAN_CHILD_RECORD.
    3. Preserves forensic provenance.
    4. Marks the ingestion run as FAILED.
    """
    missing_txid = "a" * 64
    input_rec = CanonicalTransactionInput(
        txid=missing_txid,
        input_index=0,
        address="1OrphanInputAddressXXXXXXXXXXXXXXXXX",
        amount=0.5,
        amount_satoshis=50000000,
        provenance=RecordProvenance(
            source_file_sha256="f" * 32,
            source_file_name="orphan_inputs.csv",
            source_record_index=1,
            source_record_hash="h" * 32,
        ),
    )
    result = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000101",
            source_file_path="orphan_inputs.csv",
            source_file_sha256="f" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction_input",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="dataset_hash_orphan_in",
        ),
        valid_records=[input_rec],
        quarantined_records=[],
    )

    report = persistence_service.persist_ingestion_result(db_session, result)
    db_session.commit()

    # 1. Zero transaction rows created (NO STUBS!)
    tx_count = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    assert tx_count == 0, "No synthetic transaction stub must ever be fabricated!"

    # 2. Input was NOT persisted into transaction_inputs table
    inp_count = db_session.execute(select(func.count(TransactionInputModel.id))).scalar()
    assert inp_count == 0, "Orphan input must not enter transaction_inputs table"

    # 3. Quarantined record exists with ORPHAN_CHILD_RECORD
    q_rows = db_session.execute(select(QuarantinedRecordModel)).scalars().all()
    assert len(q_rows) == 1
    q = q_rows[0]
    assert q.error_code == "ORPHAN_CHILD_RECORD"
    assert q.source_record_identifier == f"{missing_txid}:0"
    assert "Missing parent blockchain transaction" in q.error_message
    assert q.is_fatal is True

    # 4. Ingestion run reflects failure/quarantine
    assert report.status == "FAILED"
    assert report.persisted_valid == 0
    assert report.persisted_quarantined == 1

    # 5. Provenance is preserved for the quarantined record
    prov_rows = db_session.execute(
        select(RecordProvenanceModel).where(RecordProvenanceModel.entity_type == "quarantined_record")
    ).scalars().all()
    assert len(prov_rows) == 1
    assert prov_rows[0].entity_id == str(q.quarantine_id)


def test_orphan_output_quarantined_without_creating_stub(
    clean_db, db_session: Session, persistence_service: EvidencePersistenceService
):
    """Verify that an output referencing a non-existent TXID:
    1. Does NOT create a synthetic transaction stub.
    2. Quarantines the output record with ORPHAN_CHILD_RECORD.
    3. Preserves forensic provenance.
    4. Marks the ingestion run as FAILED.
    """
    missing_txid = "b" * 64
    output_rec = CanonicalTransactionOutput(
        txid=missing_txid,
        output_index=0,
        address="1OrphanOutputAddressXXXXXXXXXXXXXXXX",
        amount=1.25,
        amount_satoshis=125000000,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="e" * 32,
            source_file_name="orphan_outputs.csv",
            source_record_index=1,
            source_record_hash="g" * 32,
        ),
    )
    result = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000102",
            source_file_path="orphan_outputs.csv",
            source_file_sha256="e" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction_output",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="dataset_hash_orphan_out",
        ),
        valid_records=[output_rec],
        quarantined_records=[],
    )

    report = persistence_service.persist_ingestion_result(db_session, result)
    db_session.commit()

    # 1. Zero transaction rows created (NO STUBS!)
    tx_count = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    assert tx_count == 0, "No synthetic transaction stub must ever be fabricated!"

    # 2. Output was NOT persisted into transaction_outputs table
    out_count = db_session.execute(select(func.count(TransactionOutputModel.id))).scalar()
    assert out_count == 0, "Orphan output must not enter transaction_outputs table"

    # 3. Quarantined record exists with ORPHAN_CHILD_RECORD
    q_rows = db_session.execute(select(QuarantinedRecordModel)).scalars().all()
    assert len(q_rows) == 1
    q = q_rows[0]
    assert q.error_code == "ORPHAN_CHILD_RECORD"
    assert q.source_record_identifier == f"{missing_txid}:0"
    assert "Missing parent blockchain transaction" in q.error_message

    # 4. Ingestion run reflects failure/quarantine
    assert report.status == "FAILED"
    assert report.persisted_valid == 0
    assert report.persisted_quarantined == 1


def test_parent_first_persistence_succeeds_normally(
    clean_db, db_session: Session, persistence_service: EvidencePersistenceService
):
    """Verify that when parent transaction is persisted first:
    1. Transaction is persisted with authentic hash and timestamps.
    2. Subsequent child inputs and outputs persist successfully.
    3. Status is SUCCESS.
    4. Absolutely zero STUB_ records exist.
    """
    valid_txid = "c" * 64
    tx_rec = CanonicalTransaction(
        txid=valid_txid,
        timestamp="2026-03-01T12:00:00Z",
        fee=0.0002,
        fee_satoshis=20000,
        total_input=1.0002,
        total_input_satoshis=100020000,
        total_output=1.0,
        total_output_satoshis=100000000,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="11" * 32,
            source_file_name="valid_tx.csv",
            source_record_index=1,
            source_record_hash="22" * 32,
        ),
    )
    res_tx = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000201",
            source_file_path="valid_tx.csv",
            source_file_sha256="11" * 32,
            source_file_size_bytes=300,
            source_format="csv",
            detected_schema="transaction",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=5.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_tx",
        ),
        valid_records=[tx_rec],
        quarantined_records=[],
    )
    rep_tx = persistence_service.persist_ingestion_result(db_session, res_tx)
    db_session.commit()
    assert rep_tx.status == "SUCCESS"
    assert rep_tx.persisted_valid == 1

    # Now ingest child input
    inp_rec = CanonicalTransactionInput(
        txid=valid_txid,
        input_index=0,
        address="1ParentFirstAddressInXXXXXXXXXXXXXXX",
        amount=1.0002,
        amount_satoshis=100020000,
        provenance=RecordProvenance(
            source_file_sha256="33" * 32,
            source_file_name="valid_in.csv",
            source_record_index=1,
            source_record_hash="44" * 32,
        ),
    )
    res_inp = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000202",
            source_file_path="valid_in.csv",
            source_file_sha256="33" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction_input",
            started_at="2026-03-01T12:00:01Z",
            completed_at="2026-03-01T12:00:02Z",
            duration_ms=5.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_inp",
        ),
        valid_records=[inp_rec],
        quarantined_records=[],
    )
    rep_inp = persistence_service.persist_ingestion_result(db_session, res_inp)
    db_session.commit()
    assert rep_inp.status == "SUCCESS"
    assert rep_inp.persisted_valid == 1
    assert rep_inp.persisted_quarantined == 0

    # Now ingest child output
    out_rec = CanonicalTransactionOutput(
        txid=valid_txid,
        output_index=0,
        address="1ParentFirstAddressOutXXXXXXXXXXXXXX",
        amount=1.0,
        amount_satoshis=100000000,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="55" * 32,
            source_file_name="valid_out.csv",
            source_record_index=1,
            source_record_hash="66" * 32,
        ),
    )
    res_out = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000203",
            source_file_path="valid_out.csv",
            source_file_sha256="55" * 32,
            source_file_size_bytes=200,
            source_format="csv",
            detected_schema="transaction_output",
            started_at="2026-03-01T12:00:02Z",
            completed_at="2026-03-01T12:00:03Z",
            duration_ms=5.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_out",
        ),
        valid_records=[out_rec],
        quarantined_records=[],
    )
    rep_out = persistence_service.persist_ingestion_result(db_session, res_out)
    db_session.commit()
    assert rep_out.status == "SUCCESS"
    assert rep_out.persisted_valid == 1
    assert rep_out.persisted_quarantined == 0

    # Invariant assertion: Zero STUB records exist
    stubs = db_session.execute(
        select(BlockchainTransactionModel).where(
            BlockchainTransactionModel.canonical_content_hash.startswith("STUB_")
        )
    ).scalars().all()
    assert len(stubs) == 0, "No STUB_ records may exist in blockchain_transactions"

    # Verify authentic transaction values remain uncorrupted
    persisted_tx = db_session.get(BlockchainTransactionModel, valid_txid)
    assert persisted_tx is not None
    assert persisted_tx.fee_satoshis == 20000
    assert persisted_tx.total_input_satoshis == 100020000
    assert persisted_tx.total_output_satoshis == 100000000
    assert persisted_tx.canonical_content_hash == tx_rec.compute_canonical_hash()
