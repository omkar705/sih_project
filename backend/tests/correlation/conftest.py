"""Test fixtures and database helpers for Phase 4 Correlation test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
import hashlib
import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.core.logging import get_logger
from app.correlation import CorrelationEngineService, CorrelationRepository
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceConflictModel,
    EvidenceCorrelationModel,
    EvidenceFileModel,
    IngestionRunModel,
    NetworkObservationModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from app.db.session import get_engine

logger = get_logger("test_correlation")


@pytest.fixture(scope="session")
def engine():
    """Session-scoped SQLAlchemy engine."""
    eng = get_engine()
    yield eng


@pytest.fixture(scope="function")
def db_session(engine):
    """Function-scoped SQLAlchemy database session."""
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session: Session = session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def clean_db(db_session: Session):
    """Truncate all Phase 3 & Phase 4 tables cleanly before test execution."""
    tables = [
        "correlation_evidence_links",
        "evidence_correlations",
        "correlation_runs",
        "evidence_conflicts",
        "quarantined_records",
        "unified_observations",
        "address_transactions",
        "blockchain_addresses",
        "network_observations",
        "transaction_outputs",
        "transaction_inputs",
        "blockchain_transactions",
        "record_provenance",
        "ingestion_runs",
        "evidence_files",
    ]
    with db_session.begin():
        for t in tables:
            check_stmt = text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = :t);"
            )
            exists = db_session.execute(check_stmt, {"t": t}).scalar()
            if exists:
                db_session.execute(text(f"TRUNCATE TABLE {t} CASCADE;"))
    yield


@pytest.fixture(scope="function")
def correlation_repo():
    return CorrelationRepository()


@pytest.fixture(scope="function")
def correlation_service(correlation_repo):
    return CorrelationEngineService(repository=correlation_repo)


def seed_run_and_file(
    session: Session, file_name: str = "evidence_test.jsonl"
) -> tuple[EvidenceFileModel, IngestionRunModel]:
    """Seed an evidence file and ingestion run for provenance linkage."""
    file_hash = hashlib.sha256(file_name.encode("utf-8")).hexdigest()
    ev_file = EvidenceFileModel(
        sha256_hash=file_hash,
        file_name=file_name,
        file_size_bytes=1024,
        format="jsonl",
    )
    session.add(ev_file)
    session.flush()

    run_id = uuid.uuid4()
    now_dt = datetime.now(timezone.utc)
    ing_run = IngestionRunModel(
        id=run_id,
        evidence_file_id=ev_file.id,
        detected_schema="mempool_dump",
        schema_version="1.0.0",
        parser_version="1.0.0",
        started_at=now_dt,
        completed_at=now_dt,
        duration_ms=10.5,
        total_records=1,
        valid_records=1,
        quarantined_records=0,
        duplicate_records=0,
        status="SUCCESS",
        canonical_dataset_hash=hashlib.sha256(b"dataset").hexdigest(),
        validation_summary={},
    )
    session.add(ing_run)
    session.flush()
    return ev_file, ing_run


def seed_provenance(
    session: Session,
    file_id: int,
    run_id: uuid.UUID,
    entity_type: str,
    entity_id: str,
    record_index: int = 1,
) -> RecordProvenanceModel:
    """Seed a record_provenance entry."""
    rec_hash = hashlib.sha256(f"{entity_type}:{entity_id}:{record_index}".encode()).hexdigest()
    prov = RecordProvenanceModel(
        evidence_file_id=file_id,
        ingestion_run_id=run_id,
        source_record_index=record_index,
        source_record_hash=rec_hash,
        entity_type=entity_type,
        entity_id=entity_id,
        canonical_content_hash=rec_hash,
    )
    session.add(prov)
    session.flush()
    return prov
