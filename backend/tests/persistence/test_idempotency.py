"""Tests validating deterministic idempotency and address aggregate stability.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    EvidenceFileModel,
    IngestionRunModel,
    RecordProvenanceModel,
)
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.orchestrator import IngestionPipeline


def test_identical_file_reingestion_idempotency(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that re-ingesting the exact same evidence file does not duplicate entities
    and preserves identical state while recording provenance for both runs.
    """
    pipeline = IngestionPipeline()
    test_csv = "data/generated/transactions.csv"

    # Run 1: Initial Ingestion
    res1 = pipeline.ingest_file(test_csv)
    rep1 = persistence_service.persist_ingestion_result(db_session, res1)
    db_session.commit()

    tx_count_after_run1 = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    runs_count_after_run1 = db_session.execute(select(func.count(IngestionRunModel.id))).scalar()
    prov_count_after_run1 = db_session.execute(select(func.count(RecordProvenanceModel.id))).scalar()

    assert rep1.duplicate_records == 0
    assert rep1.conflict_records == 0
    assert tx_count_after_run1 > 0
    assert runs_count_after_run1 == 1

    # Run 2: Re-ingest the exact same evidence file
    res2 = pipeline.ingest_file(test_csv)
    rep2 = persistence_service.persist_ingestion_result(db_session, res2)
    db_session.commit()

    tx_count_after_run2 = db_session.execute(select(func.count(BlockchainTransactionModel.txid))).scalar()
    runs_count_after_run2 = db_session.execute(select(func.count(IngestionRunModel.id))).scalar()
    prov_count_after_run2 = db_session.execute(select(func.count(RecordProvenanceModel.id))).scalar()

    # Core Invariants:
    # 1. Total entities in DB unchanged
    assert tx_count_after_run2 == tx_count_after_run1
    # 2. Duplicate count in run 2 equals valid record count
    assert rep2.duplicate_records == len(res2.valid_records)
    assert rep2.conflict_records == 0
    # 3. Exactly two distinct operational runs exist
    assert runs_count_after_run2 == 2
    # 4. Provenance links exist for both runs
    assert prov_count_after_run2 == prov_count_after_run1 * 2


def test_address_aggregates_stability_on_repeated_ingestion(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify repeated ingestion of address catalog leaves address aggregates bitwise unchanged (zero inflation)."""
    pipeline = IngestionPipeline()
    address_csv = "data/generated/addresses.csv"

    # Run 1
    res1 = pipeline.ingest_file(address_csv)
    persistence_service.persist_ingestion_result(db_session, res1)
    db_session.commit()

    # Capture initial state of all addresses
    stmt = select(BlockchainAddressModel)
    initial_addrs = {a.address: (a.first_seen, a.last_seen, a.tx_count) for a in db_session.execute(stmt).scalars()}

    # Run 2: Repeat ingestion of exact same address catalog
    res2 = pipeline.ingest_file(address_csv)
    rep2 = persistence_service.persist_ingestion_result(db_session, res2)
    db_session.commit()

    # State after Run 2
    second_addrs = {a.address: (a.first_seen, a.last_seen, a.tx_count) for a in db_session.execute(stmt).scalars()}

    assert len(second_addrs) == len(initial_addrs)
    for addr, (first_dt, last_dt, tx_cnt) in initial_addrs.items():
        s_first_dt, s_last_dt, s_tx_cnt = second_addrs[addr]
        # Timestamps must remain identical
        assert s_first_dt == first_dt
        assert s_last_dt == last_dt
        # tx_count MUST NOT inflate!
        assert s_tx_cnt == tx_cnt


def test_address_window_expansion_across_files(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify ingesting subsequent evidence containing the same address expands temporal bounds."""
    from app.ingestion.models.canonical import CanonicalAddress
    from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
    from app.ingestion.orchestrator import IngestionResult

    test_addr = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"

    # Batch 1: Address observed from 10:00 to 12:00 with 5 transactions
    rec1 = CanonicalAddress(
        address=test_addr,
        address_type="legacy",
        first_seen="2026-03-01T10:00:00Z",
        last_seen="2026-03-01T12:00:00Z",
        tx_count=5,
        provenance=RecordProvenance(
            source_file_sha256="a" * 64,
            source_file_name="file_a.csv",
            source_record_index=1,
            source_record_hash="1" * 64,
        ),
    )
    res1 = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000001",
            source_file_path="file_a.csv",
            source_file_sha256="a" * 64,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="address",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash1",
        ),
        valid_records=[rec1],
        quarantined_records=[],
    )
    persistence_service.persist_ingestion_result(db_session, res1)
    db_session.commit()

    # Batch 2: Address observed in broader window 08:00 to 18:00 with 8 transactions
    rec2 = CanonicalAddress(
        address=test_addr,
        address_type="legacy",
        first_seen="2026-03-01T08:00:00Z",
        last_seen="2026-03-01T18:00:00Z",
        tx_count=8,
        provenance=RecordProvenance(
            source_file_sha256="b" * 64,
            source_file_name="file_b.csv",
            source_record_index=1,
            source_record_hash="2" * 64,
        ),
    )
    res2 = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000002",
            source_file_path="file_b.csv",
            source_file_sha256="b" * 64,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="address",
            started_at="2026-03-01T18:00:00Z",
            completed_at="2026-03-01T18:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash2",
        ),
        valid_records=[rec2],
        quarantined_records=[],
    )
    persistence_service.persist_ingestion_result(db_session, res2)
    db_session.commit()

    persisted_addr = db_session.get(BlockchainAddressModel, test_addr)
    assert persisted_addr.first_seen == datetime.fromisoformat("2026-03-01T08:00:00+00:00")
    assert persisted_addr.last_seen == datetime.fromisoformat("2026-03-01T18:00:00+00:00")
    assert persisted_addr.tx_count == 8
