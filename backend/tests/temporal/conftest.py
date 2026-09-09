"""Test fixtures and database seeding helpers for Phase 6 Temporal Intelligence test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone, timedelta
from decimal import Decimal
import hashlib
import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
    EvidenceFileModel,
    GraphRunModel,
    IngestionRunModel,
    NetworkObservationModel,
    RecordProvenanceModel,
    TemporalAnalysisRunModel,
    TemporalFindingModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from app.db.session import get_engine
from app.temporal.repository import TemporalRepository
from app.temporal.service import TemporalIntelligenceService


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
    """Truncate all tables cleanly before test execution."""
    tables = [
        "temporal_findings",
        "temporal_analysis_runs",
        "graph_runs",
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
def temporal_repo(db_session: Session):
    return TemporalRepository(db_session)


@pytest.fixture(scope="function")
def temporal_service(db_session: Session):
    return TemporalIntelligenceService(db_session)


def seed_base_file_and_run(
    session: Session, file_name: str = "phase6_temporal_test.jsonl"
) -> tuple[EvidenceFileModel, IngestionRunModel]:
    """Seed an evidence file and ingestion run for provenance linking."""
    file_hash = hashlib.sha256(file_name.encode()).hexdigest()
    ev_file = EvidenceFileModel(
        sha256_hash=file_hash,
        file_name=file_name,
        file_size_bytes=1024,
        format="jsonl",
    )
    session.add(ev_file)
    session.flush()

    ing_run = IngestionRunModel(
        evidence_file_id=ev_file.id,
        detected_schema="synthetic_mixed",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        duration_ms=10.0,
        total_records=100,
        valid_records=100,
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
    ev_file: EvidenceFileModel,
    ing_run: IngestionRunModel,
    entity_type: str,
    entity_id: str,
    record_index: int,
) -> RecordProvenanceModel:
    """Create a record_provenance link."""
    content_hash = hashlib.sha256(f"{entity_type}:{entity_id}:{record_index}".encode()).hexdigest()
    prov = RecordProvenanceModel(
        evidence_file_id=ev_file.id,
        ingestion_run_id=ing_run.id,
        source_record_index=record_index,
        source_record_hash=content_hash,
        entity_type=entity_type,
        entity_id=entity_id,
        canonical_content_hash=content_hash,
    )
    session.add(prov)
    session.flush()
    return prov


def seed_temporal_test_scenario(
    session: Session,
    base_time: datetime | None = None,
) -> dict:
    """Seed complete evidence scenario with known timestamps for temporal tests."""
    if base_time is None:
        base_time = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)

    ev_file, ing_run = seed_base_file_and_run(session)

    # 1. Transactions
    txids = [
        "1111111111111111111111111111111111111111111111111111111111111111",
        "2222222222222222222222222222222222222222222222222222222222222222",
        "3333333333333333333333333333333333333333333333333333333333333333",
    ]
    transactions = []
    tx_provs = []

    for idx, txid in enumerate(txids):
        t = base_time + timedelta(seconds=idx * 2)  # 0s, 2s, 4s
        tx = BlockchainTransactionModel(
            txid=txid,
            canonical_content_hash=hashlib.sha256(txid.encode()).hexdigest(),
            block_timestamp=t,
            fee_satoshis=1000,
            fee_btc=Decimal("0.00001000"),
            total_input_satoshis=200_000_000,
            total_input_btc=Decimal("2.00000000"),
            total_output_satoshis=199_999_000,
            total_output_btc=Decimal("1.99999000"),
            input_count=1,
            output_count=3,
        )
        session.add(tx)
        transactions.append(tx)
        p = seed_provenance(session, ev_file, ing_run, "transaction", txid, idx + 1)
        tx_provs.append(p)

        # Output addresses for dispersal motif
        for out_idx in range(3):
            addr = f"1AddressTestDispersal{out_idx}xxxxxxxxxxxx"
            out = TransactionOutputModel(
                txid=txid,
                output_index=out_idx,
                address=addr,
                amount_satoshis=66_000_000,
                amount_btc=Decimal("0.66000000"),
                script_type="p2pkh",
            )
            if not session.get(BlockchainAddressModel, addr):
                b_addr = BlockchainAddressModel(
                    address=addr,
                    address_type="p2pkh",
                    first_seen=t,
                    last_seen=t,
                    tx_count=1,
                )
                session.add(b_addr)
                session.flush()
            addr_tx = AddressTransactionModel(
                address=addr,
                txid=txid,
                seen_at=t,
            )
            session.add(addr_tx)

    # 2. Network Observations
    net_fps = [
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
        "cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc",
    ]
    network_obs = []
    net_provs = []
    for idx, fp in enumerate(net_fps):
        t = base_time + timedelta(seconds=idx * 2)
        net = NetworkObservationModel(
            observation_fingerprint=fp,
            source_observation_id=f"net_src_{idx}",
            observation_timestamp=t,
            src_ip="192.0.2.1",
            dst_ip="198.51.100.2",
            src_port=8333,
            dst_port=8333,
            txid=txids[idx],
            geo_country="US",
            asn=13335,
            packet_size_bytes=100,
            relay_protocol="bitcoin-p2p",
            canonical_content_hash=hashlib.sha256(fp.encode()).hexdigest(),
        )
        session.add(net)
        network_obs.append(net)
        p = seed_provenance(session, ev_file, ing_run, "network_observation", fp, 10 + idx)
        net_provs.append(p)

    # 3. Unified Observations
    uni_ids = ["uni_obs_001", "uni_obs_002"]
    unified_obs = []
    uni_provs = []
    for idx, u_id in enumerate(uni_ids):
        t = base_time + timedelta(seconds=idx * 2)
        uni = UnifiedObservationModel(
            observation_id=u_id,
            canonical_content_hash=hashlib.sha256(u_id.encode()).hexdigest(),
            observation_timestamp=t,
            src_ip="192.0.2.1",
            dst_ip="198.51.100.2",
            src_port=8333,
            dst_port=8333,
            txid=txids[idx],
            input_addresses=["1AddressTestDispersal0xxxxxxxxxxxx"],
            output_addresses=["1AddressTestDispersal1xxxxxxxxxxxx"],
            amounts_satoshis=[199_999_000],
            total_amount_satoshis=199_999_000,
            total_amount_btc=Decimal("1.99999000"),
            fee_satoshis=1000,
            fee_btc=Decimal("0.00001000"),
            script_type="p2pkh",
            geo_country="US",
            asn=13335,
            observation_type="TELEMETRY_RECORD",
        )
        session.add(uni)
        unified_obs.append(uni)
        p = seed_provenance(session, ev_file, ing_run, "unified_observation", u_id, 20 + idx)
        uni_provs.append(p)

    # 4. Phase 4 Correlation Runs & Correlations
    corr_run = CorrelationRunModel(
        rule_version="1.0.0",
        started_at=base_time,
        completed_at=base_time + timedelta(seconds=1),
        duration_ms=100.0,
        candidates_evaluated=10,
        correlations_created=2,
        correlations_duplicate=0,
        status="SUCCESS",
        run_summary={},
    )
    session.add(corr_run)
    session.flush()

    # Network-Unified match correlation
    corr_key1 = hashlib.sha256(b"net_uni_corr").hexdigest()
    corr1 = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type="NETWORK_UNIFIED_MATCH",
        evidence_class="OBSERVED",
        source_entity_type="IP",
        source_entity_id="ip:192.0.2.1",
        target_entity_type="IP",
        target_entity_id="ip:198.51.100.2",
        relationship_semantics="CO_OBSERVED_TELEMETRY_MATCH",
        correlation_rule_version="1.0.0",
        correlation_key=corr_key1,
        correlation_run_id=corr_run.id,
    )
    session.add(corr1)
    session.flush()

    # Link to provenance
    link1 = CorrelationEvidenceLinkModel(
        correlation_id=corr1.correlation_id,
        record_provenance_id=net_provs[0].id,
        role="SOURCE_EVIDENCE",
    )
    link2 = CorrelationEvidenceLinkModel(
        correlation_id=corr1.correlation_id,
        record_provenance_id=uni_provs[0].id,
        role="TARGET_EVIDENCE",
    )
    session.add_all([link1, link2])
    session.commit()

    return {
        "base_time": base_time,
        "txids": txids,
        "net_fps": net_fps,
        "uni_ids": uni_ids,
        "corr1": corr1,
    }
