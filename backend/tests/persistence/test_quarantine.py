"""Tests validating immutable quarantine retention and forensic audit protection.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import IngestionRunModel, QuarantinedRecordModel
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.provenance import IngestionRunManifest
from app.ingestion.models.quarantine import ErrorCode, QuarantinedRecord, ValidationCategory
from app.ingestion.orchestrator import IngestionResult


def test_quarantine_persistence_and_immutable_retention_policy(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that:
    1. Quarantined records are durably persisted to PostgreSQL.
    2. Attempting to delete an operational ingestion run that generated quarantine records
       is strictly BLOCKED by foreign key constraint (ON DELETE RESTRICT), preserving forensic history.
    """
    q_item = QuarantinedRecord(
        quarantine_id="77777777-7777-7777-7777-777777777777",
        source_file_sha256="77" * 32,
        source_file_name="malformed_evidence.csv",
        source_record_index=3,
        source_record_identifier="bad_tx_99",
        validation_category=ValidationCategory.STRUCTURAL,
        error_code=ErrorCode.ERR_PORT_OUT_OF_BOUNDS,
        error_message="Port 70000 exceeds maximum allowable 65535",
        field_name="dst_port",
        raw_record_snippet="bad_tx_99,192.168.1.1,10.0.0.1,8333,70000",
        is_fatal=False,
        quarantined_at="2026-03-01T16:00:00Z",
    )

    res = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="88888888-8888-8888-8888-888888888888",
            source_file_path="malformed_evidence.csv",
            source_file_sha256="77" * 32,
            source_file_size_bytes=300,
            source_format="csv",
            detected_schema="network_observation",
            started_at="2026-03-01T16:00:00Z",
            completed_at="2026-03-01T16:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=0,
            quarantined_records=1,
            duplicate_records=0,
            status="PARTIAL_SUCCESS",
            canonical_dataset_hash="empty_hash",
        ),
        valid_records=[],
        quarantined_records=[q_item],
    )

    persistence_service.persist_ingestion_result(db_session, res)
    db_session.commit()

    # 1. Verify quarantine record exists in DB
    q_stmt = select(QuarantinedRecordModel).where(
        QuarantinedRecordModel.quarantine_id == "77777777-7777-7777-7777-777777777777"
    )
    persisted_q = db_session.execute(q_stmt).scalar_one()
    assert persisted_q.error_code == ErrorCode.ERR_PORT_OUT_OF_BOUNDS
    assert persisted_q.source_record_index == 3

    # 2. Forensic Invariant: Attempting to delete the parent IngestionRun must fail with IntegrityError (ON DELETE RESTRICT)
    import uuid
    from sqlalchemy import text
    run_uuid = uuid.UUID("88888888-8888-8888-8888-888888888888")
    run_obj = db_session.get(IngestionRunModel, run_uuid)
    assert run_obj is not None, "IngestionRunModel record must exist"

    with pytest.raises(IntegrityError):
        db_session.execute(text("DELETE FROM ingestion_runs WHERE id = :rid"), {"rid": str(run_uuid)})
        db_session.flush()

    db_session.rollback()

    # Verify quarantine record survived untouched
    surviving_q = db_session.execute(q_stmt).scalar_one()
    assert surviving_q is not None
