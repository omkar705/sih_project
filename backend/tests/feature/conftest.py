"""Test fixtures and database seeding helpers for Phase 7 Behavioral Feature Engine test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone, timedelta
from decimal import Decimal
import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import (
    AddressTransactionModel,
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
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
from app.feature.repository import FeatureRepository
from app.feature.service import BehavioralFeatureService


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
        "behavioral_feature_records",
        "behavioral_feature_runs",
        "temporal_findings",
        "temporal_analysis_runs",
        "graph_runs",
        "correlation_evidence_links",
        "evidence_correlations",
        "correlation_runs",
        "address_transactions",
        "transaction_inputs",
        "transaction_outputs",
        "blockchain_transactions",
        "network_observations",
        "unified_observations",
        "blockchain_addresses",
        "record_provenance",
        "ingestion_runs",
        "evidence_files",
    ]
    for tbl in tables:
        db_session.execute(text(f"TRUNCATE TABLE {tbl} CASCADE;"))
    db_session.commit()
    yield db_session


@pytest.fixture(scope="function")
def seeded_db(clean_db: Session):
    """Seed comprehensive evidence spanning Phase 3, Phase 4, Phase 5, and Phase 6."""
    now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)

    # 1. Evidence File & Ingestion Run
    ef = EvidenceFileModel(
        sha256_hash="a" * 64,
        file_name="seed_evidence.json",
        file_size_bytes=1024,
        format="JSON",
    )
    clean_db.add(ef)
    clean_db.flush()

    ing = IngestionRunModel(
        id=uuid.uuid4(),
        evidence_file_id=ef.id,
        detected_schema="seed_schema",
        started_at=now,
        completed_at=now,
        duration_ms=Decimal("12.50"),
        total_records=10,
        valid_records=10,
        quarantined_records=0,
        duplicate_records=0,
        status="SUCCESS",
        canonical_dataset_hash="b" * 64,
    )
    clean_db.add(ing)
    clean_db.flush()

    # 2. Record Provenance
    prov1 = RecordProvenanceModel(
        evidence_file_id=ef.id,
        ingestion_run_id=ing.id,
        source_record_index=1,
        source_record_hash="c" * 64,
        entity_type="transaction",
        entity_id="tx_seed_1" + "0" * 55,
        canonical_content_hash="d" * 64,
    )
    prov2 = RecordProvenanceModel(
        evidence_file_id=ef.id,
        ingestion_run_id=ing.id,
        source_record_index=2,
        source_record_hash="e" * 64,
        entity_type="transaction",
        entity_id="tx_seed_2" + "0" * 55,
        canonical_content_hash="f" * 64,
    )
    clean_db.add_all([prov1, prov2])
    clean_db.flush()

    # 3. Blockchain Transactions
    txid1 = "tx_seed_1" + "0" * 55
    txid2 = "tx_seed_2" + "0" * 55

    tx1 = BlockchainTransactionModel(
        txid=txid1,
        canonical_content_hash="1" * 64,
        block_timestamp=now,
        fee_satoshis=10000,
        fee_btc=Decimal("0.00010000"),
        total_input_satoshis=1000000,
        total_input_btc=Decimal("0.01000000"),
        total_output_satoshis=990000,
        total_output_btc=Decimal("0.00990000"),
        input_count=1,
        output_count=2,
        dominant_script_type="p2wpkh",
    )
    tx2 = BlockchainTransactionModel(
        txid=txid2,
        canonical_content_hash="2" * 64,
        block_timestamp=now + timedelta(seconds=60),
        fee_satoshis=15000,
        fee_btc=Decimal("0.00015000"),
        total_input_satoshis=500000,
        total_input_btc=Decimal("0.00500000"),
        total_output_satoshis=485000,
        total_output_btc=Decimal("0.00485000"),
        input_count=1,
        output_count=1,
        dominant_script_type="p2pkh",
    )
    clean_db.add_all([tx1, tx2])
    clean_db.flush()

    # Inputs and Outputs
    addr_alice = "bc1qalice000000000000000000000000000000000"
    addr_bob = "bc1qbob00000000000000000000000000000000000"
    addr_charlie = "1Charlie0000000000000000000000000000000"

    in1 = TransactionInputModel(
        txid=txid1,
        input_index=0,
        address=addr_alice,
        amount_satoshis=1000000,
        amount_btc=Decimal("0.01000000"),
    )
    out1_1 = TransactionOutputModel(
        txid=txid1,
        output_index=0,
        address=addr_bob,
        amount_satoshis=900000,
        amount_btc=Decimal("0.00900000"),
        script_type="p2wpkh",
    )
    out1_2 = TransactionOutputModel(
        txid=txid1,
        output_index=1,
        address=addr_charlie,
        amount_satoshis=90000,
        amount_btc=Decimal("0.00090000"),
        script_type="p2pkh",
    )

    in2 = TransactionInputModel(
        txid=txid2,
        input_index=0,
        address=addr_bob,
        amount_satoshis=500000,
        amount_btc=Decimal("0.00500000"),
    )
    out2_1 = TransactionOutputModel(
        txid=txid2,
        output_index=0,
        address=addr_charlie,
        amount_satoshis=485000,
        amount_btc=Decimal("0.00485000"),
        script_type="p2pkh",
    )
    clean_db.add_all([in1, out1_1, out1_2, in2, out2_1])

    # 4. Addresses
    b_addr_alice = BlockchainAddressModel(
        address=addr_alice,
        address_type="p2wpkh",
        first_seen=now,
        last_seen=now,
        tx_count=1,
    )
    b_addr_bob = BlockchainAddressModel(
        address=addr_bob,
        address_type="p2wpkh",
        first_seen=now,
        last_seen=now + timedelta(seconds=60),
        tx_count=2,
    )
    b_addr_charlie = BlockchainAddressModel(
        address=addr_charlie,
        address_type="p2pkh",
        first_seen=now,
        last_seen=now + timedelta(seconds=60),
        tx_count=2,
    )
    clean_db.add_all([b_addr_alice, b_addr_bob, b_addr_charlie])

    at1 = AddressTransactionModel(address=addr_alice, txid=txid1, seen_at=now)
    at2 = AddressTransactionModel(address=addr_bob, txid=txid1, seen_at=now)
    at3 = AddressTransactionModel(address=addr_bob, txid=txid2, seen_at=now + timedelta(seconds=60))
    at4 = AddressTransactionModel(address=addr_charlie, txid=txid1, seen_at=now)
    at5 = AddressTransactionModel(address=addr_charlie, txid=txid2, seen_at=now + timedelta(seconds=60))
    clean_db.add_all([at1, at2, at3, at4, at5])

    # 5. Network & Unified Observations
    net1 = NetworkObservationModel(
        observation_fingerprint="fp_net_1" + "0" * 56,
        observation_timestamp=now,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid1,
        geo_country="US",
        asn=12345,
        packet_size_bytes=250,
        canonical_content_hash="3" * 64,
    )
    net2 = NetworkObservationModel(
        observation_fingerprint="fp_net_2" + "0" * 56,
        observation_timestamp=now + timedelta(seconds=30),
        src_ip="192.0.2.1",
        dst_ip="198.51.100.2",
        src_port=8333,
        dst_port=8333,
        txid=txid1,
        geo_country="US",
        asn=12345,
        packet_size_bytes=250,
        canonical_content_hash="4" * 64,
    )
    uni1 = UnifiedObservationModel(
        observation_id="uni_obs_1",
        canonical_content_hash="5" * 64,
        observation_timestamp=now + timedelta(seconds=10),
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid1,
        total_amount_satoshis=990000,
        total_amount_btc=Decimal("0.00990000"),
        fee_satoshis=10000,
        fee_btc=Decimal("0.00010000"),
        script_type="p2wpkh",
        geo_country="US",
        asn=12345,
        observation_type="TELEMETRY_MATCH",
    )
    clean_db.add_all([net1, net2, uni1])
    clean_db.flush()

    # 6. Phase 4 Correlations
    c_run = CorrelationRunModel(
        id=uuid.uuid4(),
        started_at=now,
        completed_at=now,
        duration_ms=10.0,
        candidates_evaluated=5,
        correlations_created=2,
        correlations_duplicate=0,
        status="SUCCESS",
    )
    clean_db.add(c_run)
    clean_db.flush()

    corr1_id = uuid.uuid4()
    corr1 = EvidenceCorrelationModel(
        correlation_id=corr1_id,
        correlation_type="NETWORK_OBSERVED_TRANSACTION",
        evidence_class="OBSERVED",
        source_entity_type="IP",
        source_entity_id="192.0.2.1",
        target_entity_type="TRANSACTION",
        target_entity_id=txid1,
        relationship_semantics="IP_OBSERVED_RELAYING_TRANSACTION",
        correlation_key="k1" + "0" * 62,
        correlation_run_id=c_run.id,
    )
    clean_db.add(corr1)
    clean_db.flush()

    link1 = CorrelationEvidenceLinkModel(
        correlation_id=corr1_id,
        record_provenance_id=prov1.id,
        role="TRANSACTION_EVIDENCE",
    )
    clean_db.add(link1)
    clean_db.flush()

    # 7. Phase 6 Temporal Findings
    t_run = TemporalAnalysisRunModel(
        id=uuid.uuid4(),
        analysis_version="1.0.0",
        started_at=now,
        completed_at=now,
        duration_ms=15.0,
        status="SUCCESS",
        findings_count=3,
        canonical_result_hash="t_hash_" + "0" * 57,
    )
    clean_db.add(t_run)
    clean_db.flush()

    tf_burst = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=t_run.id,
        finding_type="ACTIVITY_BURST",
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        window_start=now,
        window_end=now + timedelta(seconds=60),
        event_count=3,
        elapsed_seconds=30.0,
        value_satoshis=None,
        supporting_provenance_ids=[prov1.id],
        evidence_class="DERIVED",
        explanation="Activity burst for IP",
        parameters={"window_seconds": 60.0},
        deterministic_finding_key="burst_key_" + "0" * 54,
    )
    tf_flow = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=t_run.id,
        finding_type="VALUE_VELOCITY_FLOW",
        entity_type="TRANSACTION",
        entity_id=f"tx:{txid1}",
        window_start=now,
        window_end=now,
        event_count=1,
        elapsed_seconds=0.0,
        value_satoshis=990000,
        supporting_provenance_ids=[prov1.id],
        evidence_class="DERIVED",
        explanation="High value velocity flow",
        parameters={"threshold_satoshis": 500000},
        deterministic_finding_key="flow_key_" + "0" * 55,
    )
    tf_coord = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=t_run.id,
        finding_type="COORDINATED_ACTIVITY_CANDIDATE",
        entity_type="MULTI_ENTITY",
        entity_id="MULTI_ENTITY",
        window_start=now,
        window_end=now + timedelta(seconds=60),
        event_count=2,
        elapsed_seconds=60.0,
        value_satoshis=1475000,
        supporting_provenance_ids=[prov1.id, prov2.id],
        evidence_class="DERIVED",
        explanation="Coordinated activity detected across multiple entities",
        parameters={"participating_entity_ids": ["ip:192.0.2.1", f"tx:{txid1}", f"address:{addr_bob}"]},
        deterministic_finding_key="coord_key_" + "0" * 54,
    )
    clean_db.add_all([tf_burst, tf_flow, tf_coord])
    clean_db.commit()

    return clean_db
