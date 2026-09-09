"""Test fixtures and database seeding helpers for Phase 5 Evidence Graph test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import uuid
import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    ProvenanceRole,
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
from app.db.session import get_engine
from app.graph.builder import EvidenceGraphBuilder
from app.graph.repository import GraphRepository
from app.graph.service import EvidenceGraphService
from app.graph.validation import EvidenceGraphValidator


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
    """Truncate all Phase 3, Phase 4, and Phase 5 tables cleanly before test execution."""
    tables = [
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
def graph_repo():
    return GraphRepository()


@pytest.fixture(scope="function")
def graph_builder(graph_repo):
    return EvidenceGraphBuilder(repository=graph_repo)


@pytest.fixture(scope="function")
def graph_validator():
    return EvidenceGraphValidator()


@pytest.fixture(scope="function")
def graph_service(graph_builder, graph_validator):
    return EvidenceGraphService(builder=graph_builder, validator=graph_validator)


def seed_base_file_and_run(
    session: Session, file_name: str = "phase5_test.jsonl"
) -> tuple[EvidenceFileModel, IngestionRunModel]:
    """Seed an evidence file and ingestion run for provenance linking."""
    file_hash = hashlib.sha256(file_name.encode("utf-8")).hexdigest()
    ev_file = EvidenceFileModel(
        sha256_hash=file_hash,
        file_name=file_name,
        file_size_bytes=2048,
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
        duration_ms=15.0,
        total_records=5,
        valid_records=5,
        quarantined_records=0,
        duplicate_records=0,
        status="SUCCESS",
        canonical_dataset_hash=hashlib.sha256(b"phase5_dataset").hexdigest(),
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
    """Seed a record_provenance row."""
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


def seed_correlation_run(session: Session) -> CorrelationRunModel:
    """Seed a correlation_runs record."""
    crun = CorrelationRunModel(
        id=uuid.uuid4(),
        rule_version="1.0.0",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        duration_ms=25.0,
        candidates_evaluated=10,
        correlations_created=5,
        correlations_duplicate=0,
        status="SUCCESS",
        run_summary={},
    )
    session.add(crun)
    session.flush()
    return crun


def seed_transaction(
    session: Session,
    txid: str = "a" * 64,
    fee_satoshis: int = 1500,
    timestamp: datetime = None,
) -> BlockchainTransactionModel:
    """Seed a valid confirmed BlockchainTransactionModel."""
    now_dt = timestamp or datetime.now(timezone.utc)
    tx = BlockchainTransactionModel(
        txid=txid,
        block_timestamp=now_dt,
        fee_satoshis=fee_satoshis,
        fee_btc=Decimal(str(fee_satoshis)) / Decimal("100000000"),
        total_input_satoshis=100000,
        total_input_btc=Decimal("0.001"),
        total_output_satoshis=100000 - fee_satoshis,
        total_output_btc=Decimal(str(100000 - fee_satoshis)) / Decimal("100000000"),
        input_count=1,
        output_count=1,
        dominant_script_type="P2WPKH",
        canonical_content_hash=hashlib.sha256(f"tx:{txid}".encode()).hexdigest(),
    )
    session.add(tx)
    session.flush()
    return tx


def seed_address(
    session: Session,
    address: str = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
    address_type: str = "P2PKH",
    timestamp: datetime = None,
    tx_count: int = 1,
) -> BlockchainAddressModel:
    """Seed a valid BlockchainAddressModel."""
    now_dt = timestamp or datetime.now(timezone.utc)
    addr = BlockchainAddressModel(
        address=address,
        address_type=address_type,
        first_seen=now_dt,
        last_seen=now_dt,
        tx_count=tx_count,
    )
    session.add(addr)
    session.flush()
    return addr


def seed_network_observation(
    session: Session,
    fingerprint: str = "f" * 64,
    src_ip: str = "192.0.2.1",
    dst_ip: str = "198.51.100.2",
    src_port: int = 8333,
    dst_port: int = 54321,
    txid: str = None,
    timestamp: datetime = None,
    source_observation_id: str = "net_obs_1",
) -> NetworkObservationModel:
    """Seed a valid NetworkObservationModel."""
    now_dt = timestamp or datetime.now(timezone.utc)
    net_obs = NetworkObservationModel(
        observation_fingerprint=fingerprint,
        source_observation_id=source_observation_id,
        observation_timestamp=now_dt,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        txid=txid,
        geo_country="US",
        asn=13335,
        packet_size_bytes=250,
        relay_protocol="bitcoin-p2p",
        canonical_content_hash=hashlib.sha256(f"net:{fingerprint}".encode()).hexdigest(),
    )
    session.add(net_obs)
    session.flush()
    return net_obs


def seed_unified_observation(
    session: Session,
    observation_id: str = "uni_obs_1",
    src_ip: str = "192.0.2.1",
    dst_ip: str = "198.51.100.2",
    src_port: int = 8333,
    dst_port: int = 54321,
    txid: str = None,
    timestamp: datetime = None,
) -> UnifiedObservationModel:
    """Seed a valid UnifiedObservationModel."""
    now_dt = timestamp or datetime.now(timezone.utc)
    uni_obs = UnifiedObservationModel(
        observation_id=observation_id,
        observation_timestamp=now_dt,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        txid=txid,
        input_addresses=["1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"],
        output_addresses=["1BoatSLRHtKNngkdXEeobR76b53LETtpyT"],
        amounts_satoshis=[100000],
        total_amount_satoshis=100000,
        total_amount_btc=Decimal("0.001"),
        fee_satoshis=1500,
        fee_btc=Decimal("0.000015"),
        script_type="P2PKH",
        geo_country="US",
        asn=13335,
        observation_type="TELEMETRY_RECORD",
        canonical_content_hash=hashlib.sha256(f"uni:{observation_id}".encode()).hexdigest(),
    )
    session.add(uni_obs)
    session.flush()
    return uni_obs
