"""Tests verifying deterministic SHA-256 keys and idempotent duplicate handling.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Standard Phrasing / Specification:
"Deterministic correlation identity using SHA-256; duplicate execution is
prevented by the deterministic key and database uniqueness constraint, with
standard cryptographic collision resistance."
"""

from datetime import datetime, timezone
import hashlib
import pytest
from sqlalchemy import func, select

from app.correlation import (
    CorrelationEngineService,
    CorrelationRunRequest,
    CorrelationType,
    generate_correlation_key,
)
from app.db.models import (
    BlockchainTransactionModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_sha256_key_determinism():
    """Verify deterministic SHA-256 correlation key calculation."""
    key1 = generate_correlation_key(
        correlation_type="NETWORK_TO_TRANSACTION",
        source_entity_type="network_observation",
        source_entity_id="fp_12345",
        target_entity_type="transaction",
        target_entity_id="tx_67890",
    )
    expected_raw = "NETWORK_TO_TRANSACTION|network_observation|fp_12345|transaction|tx_67890|"
    expected_hash = hashlib.sha256(expected_raw.encode("utf-8")).hexdigest()
    assert key1 == expected_hash

    # Key with intermediate entity
    key2 = generate_correlation_key(
        correlation_type="NETWORK_TO_ADDRESS_DERIVED",
        source_entity_type="network_observation",
        source_entity_id="fp_12345",
        target_entity_type="address",
        target_entity_id="addr_abc",
        intermediate_entity_id="tx_67890",
    )
    expected_derived_raw = "NETWORK_TO_ADDRESS_DERIVED|network_observation|fp_12345|address|addr_abc|tx_67890"
    assert key2 == hashlib.sha256(expected_derived_raw.encode("utf-8")).hexdigest()


def test_repeated_correlation_run_idempotency(clean_db, db_session, correlation_service):
    """Re-executing the correlation engine on identical evidence creates zero duplicate rows."""
    ev_file, ing_run = seed_run_and_file(db_session, "idempotency_test.jsonl")
    txid = "1" * 64
    now_dt = datetime.now(timezone.utc)

    # Seed transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="2" * 64,
        block_timestamp=now_dt,
        fee_satoshis=1000,
        fee_btc=0.00001,
        total_input_satoshis=50000,
        total_input_btc=0.0005,
        total_output_satoshis=49000,
        total_output_btc=0.00049,
        input_count=1,
        output_count=1,
        dominant_script_type="p2pkh",
    )
    db_session.add(tx)
    seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    # Seed network observation
    obs_fp = hashlib.sha256(b"idemp_net").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=obs_fp,
        source_observation_id="net_idemp_001",
        observation_timestamp=now_dt,
        src_ip="198.51.100.44",
        dst_ip="192.0.2.88",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="US",
        asn=13335,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="3" * 64,
    )
    db_session.add(net_obs)
    db_session.flush()
    seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", obs_fp, 2)

    # First run
    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_TO_TRANSACTION])
    summary1 = correlation_service.run_correlation(db_session, req)

    assert summary1.status == "SUCCESS"
    assert summary1.correlations_created == 1
    assert summary1.correlations_duplicate == 0

    count1 = db_session.execute(select(func.count(EvidenceCorrelationModel.id))).scalar()
    assert count1 == 1

    # Second run (exact same evidence)
    summary2 = correlation_service.run_correlation(db_session, req)

    assert summary2.status == "SUCCESS"
    assert summary2.correlations_created == 0
    assert summary2.correlations_duplicate == 1

    count2 = db_session.execute(select(func.count(EvidenceCorrelationModel.id))).scalar()
    assert count2 == 1  # Exactly unchanged
