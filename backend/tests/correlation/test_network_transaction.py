"""Rule A tests: Correlating network observations with confirmed blockchain transactions.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
import hashlib
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_rule_a_network_to_transaction_success(clean_db, db_session, correlation_service):
    """Rule A: Network telemetry matching confirmed blockchain transaction creates OBSERVED correlation."""
    ev_file, ing_run = seed_run_and_file(db_session, "net_tx_test.jsonl")
    txid = "a" * 64
    now_dt = datetime.now(timezone.utc)

    # 1. Seed confirmed blockchain transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="1" * 64,
        block_timestamp=now_dt,
        fee_satoshis=1000,
        fee_btc=0.00001,
        total_input_satoshis=50000,
        total_input_btc=0.0005,
        total_output_satoshis=49000,
        total_output_btc=0.00049,
        input_count=1,
        output_count=2,
        dominant_script_type="p2wpkh",
    )
    db_session.add(tx)
    db_session.flush()
    tx_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    # 2. Seed network observation with matching txid
    obs_fp = hashlib.sha256(b"fp_net_1").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=obs_fp,
        source_observation_id="net_obs_001",
        observation_timestamp=now_dt,
        src_ip="192.168.1.10",
        dst_ip="10.0.0.2",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="IN",
        asn=13335,
        packet_size_bytes=256,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="2" * 64,
    )
    db_session.add(net_obs)
    db_session.flush()
    net_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", obs_fp, 2)

    # 3. Run correlation
    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_TO_TRANSACTION])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 1
    assert summary.correlations_duplicate == 0
    assert summary.candidates_evaluated == 1

    # 4. Verify correlation record
    corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.NETWORK_TO_TRANSACTION.value
        )
    ).scalar_one()

    assert corr.evidence_class == "OBSERVED"
    assert corr.relationship_semantics == "OBSERVED_ASSOCIATED_WITH_TX"
    assert corr.source_entity_type == "network_observation"
    assert corr.source_entity_id == obs_fp
    assert corr.target_entity_type == "transaction"
    assert corr.target_entity_id == txid
    assert corr.intermediate_entity_type is None
    assert corr.intermediate_entity_id is None

    # 5. Verify provenance links
    links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == corr.correlation_id
        )
    ).scalars().all()

    assert len(links) == 2
    roles = {l.role: l.record_provenance_id for l in links}
    assert roles["SOURCE_EVIDENCE"] == net_prov.id
    assert roles["TARGET_EVIDENCE"] == tx_prov.id


def test_rule_a_unconfirmed_network_tx_not_correlated(clean_db, db_session, correlation_service):
    """Network observation referencing a TXID not confirmed in blockchain_transactions is not correlated."""
    ev_file, ing_run = seed_run_and_file(db_session, "unconfirmed.jsonl")
    obs_fp = hashlib.sha256(b"fp_net_unconfirmed").hexdigest()
    now_dt = datetime.now(timezone.utc)

    net_obs = NetworkObservationModel(
        observation_fingerprint=obs_fp,
        source_observation_id="net_obs_unconfirmed",
        observation_timestamp=now_dt,
        src_ip="192.168.1.10",
        dst_ip="10.0.0.2",
        src_port=8333,
        dst_port=8333,
        txid="b" * 64,  # NOT in blockchain_transactions
        geo_country="IN",
        asn=13335,
        packet_size_bytes=256,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="3" * 64,
    )
    db_session.add(net_obs)
    db_session.flush()
    seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", obs_fp, 1)

    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_TO_TRANSACTION])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 0
    assert summary.candidates_evaluated == 0
