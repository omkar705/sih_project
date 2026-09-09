"""Rule E tests: Exact deterministic co-observed telemetry matching.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Key Invariant:
Matching uses 100% exact equality on ALL 6 canonical fields:
txid, src_ip, dst_ip, src_port, dst_port, timestamp.
Zero undocumented tolerance. Zero fuzzy matching.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import uuid
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
    UnifiedObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_rule_e_exact_match_success(clean_db, db_session, correlation_service):
    """Rule E: Exact equality across all 6 fields creates CO_OBSERVED_TELEMETRY_MATCH correlation."""
    ev_file, ing_run = seed_run_and_file(db_session, "exact_match_test.jsonl")
    txid = "f" * 64
    exact_ts = datetime(2026, 9, 9, 12, 30, 45, tzinfo=timezone.utc)

    # 1. Seed NetworkObservationModel
    net_fp = hashlib.sha256(b"exact_net_1").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=net_fp,
        source_observation_id="net_exact_001",
        observation_timestamp=exact_ts,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="US",
        asn=15169,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="b" * 64,
    )
    db_session.add(net_obs)
    net_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", net_fp, 1)

    # 2. Seed UnifiedObservationModel with identical 6 fields
    uni_id = uuid.uuid4()
    uni_obs = UnifiedObservationModel(
        observation_id=uni_id,
        canonical_content_hash="c" * 64,
        observation_timestamp=exact_ts,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        input_addresses=[],
        output_addresses=[],
        amounts_satoshis=[],
        total_amount_satoshis=0,
        total_amount_btc=0.0,
        fee_satoshis=0,
        fee_btc=0.0,
        script_type="p2wpkh",
        geo_country="US",
        asn=15169,
        observation_type="mempool_packet",
    )
    db_session.add(uni_obs)
    db_session.flush()
    uni_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "unified_observation", str(uni_id), 2)

    # 3. Run Rule E
    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_UNIFIED_MATCH])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 1

    # 4. Verify correlation record
    corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.NETWORK_UNIFIED_MATCH.value
        )
    ).scalar_one()

    assert corr.evidence_class == "OBSERVED"
    assert corr.relationship_semantics == "CO_OBSERVED_TELEMETRY_MATCH"
    assert corr.source_entity_type == "network_observation"
    assert corr.source_entity_id == net_fp
    assert corr.target_entity_type == "unified_observation"
    assert corr.target_entity_id == str(uni_id)

    # Verify provenance
    links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == corr.correlation_id
        )
    ).scalars().all()
    assert len(links) == 2
    roles = {l.role: l.record_provenance_id for l in links}
    assert roles["SOURCE_EVIDENCE"] == net_prov.id
    assert roles["TARGET_EVIDENCE"] == uni_prov.id


def test_rule_e_fails_on_timestamp_deviation(clean_db, db_session, correlation_service):
    """Zero tolerance: Timestamp deviating even slightly must NOT match."""
    ev_file, ing_run = seed_run_and_file(db_session, "ts_deviation_test.jsonl")
    txid = "f" * 64
    ts_net = datetime(2026, 9, 9, 12, 30, 45, tzinfo=timezone.utc)
    ts_uni = ts_net + timedelta(seconds=1)  # 1 second offset

    net_fp = hashlib.sha256(b"ts_dev_net").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=net_fp,
        source_observation_id="net_ts_dev",
        observation_timestamp=ts_net,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="US",
        asn=15169,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="d" * 64,
    )
    db_session.add(net_obs)

    uni_id = uuid.uuid4()
    uni_obs = UnifiedObservationModel(
        observation_id=uni_id,
        canonical_content_hash="e" * 64,
        observation_timestamp=ts_uni,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        input_addresses=[],
        output_addresses=[],
        amounts_satoshis=[],
        total_amount_satoshis=0,
        total_amount_btc=0.0,
        fee_satoshis=0,
        fee_btc=0.0,
        script_type="p2wpkh",
        geo_country="US",
        asn=15169,
        observation_type="mempool_packet",
    )
    db_session.add(uni_obs)
    db_session.flush()

    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_UNIFIED_MATCH])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 0


def test_rule_e_fails_on_port_deviation(clean_db, db_session, correlation_service):
    """Port deviation must NOT match."""
    ev_file, ing_run = seed_run_and_file(db_session, "port_deviation_test.jsonl")
    txid = "f" * 64
    exact_ts = datetime(2026, 9, 9, 12, 30, 45, tzinfo=timezone.utc)

    net_fp = hashlib.sha256(b"port_dev_net").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=net_fp,
        source_observation_id="net_port_dev",
        observation_timestamp=exact_ts,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="US",
        asn=15169,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="f" * 64,
    )
    db_session.add(net_obs)

    uni_id = uuid.uuid4()
    uni_obs = UnifiedObservationModel(
        observation_id=uni_id,
        canonical_content_hash="10" * 32,
        observation_timestamp=exact_ts,
        src_ip="192.0.2.1",
        dst_ip="198.51.100.1",
        src_port=18333,  # Port mismatch
        dst_port=8333,
        txid=txid,
        input_addresses=[],
        output_addresses=[],
        amounts_satoshis=[],
        total_amount_satoshis=0,
        total_amount_btc=0.0,
        fee_satoshis=0,
        fee_btc=0.0,
        script_type="p2wpkh",
        geo_country="US",
        asn=15169,
        observation_type="mempool_packet",
    )
    db_session.add(uni_obs)
    db_session.flush()

    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_UNIFIED_MATCH])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 0
