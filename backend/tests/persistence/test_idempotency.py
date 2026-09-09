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


def test_mixed_snapshot_and_granular_address_tx_count_invariant(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify the formal invariant:
    tx_count(A) = max(max S(A), |T(A)|)
    Guarantees no additive corruption or inflation between snapshot and granular feeds.
    """
    from app.ingestion.models.canonical import CanonicalAddress, CanonicalTransaction, CanonicalTransactionInput
    from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
    from app.ingestion.orchestrator import IngestionResult

    target_addr = "1MixedInvariantTestAddressXXXXXXXXXX"

    # Step 1: Snapshot establishes count = 100
    snap_rec = CanonicalAddress(
        address=target_addr,
        address_type="legacy",
        first_seen="2026-03-01T10:00:00Z",
        last_seen="2026-03-01T12:00:00Z",
        tx_count=100,
        provenance=RecordProvenance(
            source_file_sha256="s1" * 32,
            source_file_name="snapshot.csv",
            source_record_index=1,
            source_record_hash="h1" * 32,
        ),
    )
    res_snap = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="00000000-0000-0000-0000-000000000010",
            source_file_path="snapshot.csv",
            source_file_sha256="s1" * 32,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="address",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=5.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="snap_hash",
        ),
        valid_records=[snap_rec],
        quarantined_records=[],
    )
    persistence_service.persist_ingestion_result(db_session, res_snap)
    db_session.commit()

    addr_in_db = db_session.get(BlockchainAddressModel, target_addr)
    assert addr_in_db.tx_count == 100

    # Step 2: Ingest 3 parent transactions first (parent-first persistence)
    for i in range(1, 4):
        txid = f"{i}" * 64
        tx_rec = CanonicalTransaction(
            txid=txid,
            timestamp="2026-03-01T12:00:00Z",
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
                source_file_sha256="tx" * 32,
                source_file_name="txs.csv",
                source_record_index=i,
                source_record_hash="th" * 32,
            ),
        )
        res_tx = IngestionResult(
            manifest=IngestionRunManifest(
                run_id=f"00000000-0000-0000-0000-0000000000{i+20}",
                source_file_path="txs.csv",
                source_file_sha256="tx" * 32,
                source_file_size_bytes=100,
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
                canonical_dataset_hash=f"tx_hash_{i}",
            ),
            valid_records=[tx_rec],
            quarantined_records=[],
        )
        persistence_service.persist_ingestion_result(db_session, res_tx)
        db_session.commit()

    # Step 3: Ingest 3 distinct granular inputs for this address
    # Invariant: |T(A)| = 3 <= 100 => tx_count must STAY 100 (NOT sum to 103!)
    for i in range(1, 4):
        txid = f"{i}" * 64
        input_rec = CanonicalTransactionInput(
            txid=txid,
            input_index=0,
            address=target_addr,
            amount=0.01,
            amount_satoshis=1000000,
            provenance=RecordProvenance(
                source_file_sha256="g1" * 32,
                source_file_name="granular.csv",
                source_record_index=i,
                source_record_hash="gh" * 32,
            ),
        )
        res_in = IngestionResult(
            manifest=IngestionRunManifest(
                run_id=f"00000000-0000-0000-0000-0000000000{i+10}",
                source_file_path="granular.csv",
                source_file_sha256="g1" * 32,
                source_file_size_bytes=100,
                source_format="csv",
                detected_schema="transaction_input",
                started_at="2026-03-01T12:00:00Z",
                completed_at="2026-03-01T12:00:01Z",
                duration_ms=5.0,
                total_records=1,
                valid_records=1,
                quarantined_records=0,
                duplicate_records=0,
                status="SUCCESS",
                canonical_dataset_hash=f"in_hash_{i}",
            ),
            valid_records=[input_rec],
            quarantined_records=[],
        )
        persistence_service.persist_ingestion_result(db_session, res_in)
        db_session.commit()

    addr_in_db = db_session.get(BlockchainAddressModel, target_addr)
    # tx_count must remain 100 because 100 >= 3
    assert addr_in_db.tx_count == 100

    # Step 3: Re-ingest the exact same granular transaction with a new operational run_id
    # Invariant: zero count inflation on repeated ingestion
    res_in_repeat = IngestionResult(
        manifest=res_in.manifest.model_copy(update={"run_id": "00000000-0000-0000-0000-000000000099"}),
        valid_records=res_in.valid_records,
        quarantined_records=res_in.quarantined_records,
    )
    rep_repeat = persistence_service.persist_ingestion_result(db_session, res_in_repeat)
    db_session.commit()
    assert rep_repeat.duplicate_records == 1
    addr_in_db = db_session.get(BlockchainAddressModel, target_addr)
    assert addr_in_db.tx_count == 100
