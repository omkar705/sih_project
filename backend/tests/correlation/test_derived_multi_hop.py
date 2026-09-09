"""Rule D tests: Multi-hop derivation preserving intermediate transaction TXID.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Key Invariant:
Chain: network_observation -> transaction -> address.
The intermediate transaction TXID MUST remain persisted in intermediate_entity_id.
The relationship is NEVER collapsed into an direct unevidenced IP -> address link.
"""

from datetime import datetime, timezone
import hashlib
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_rule_d_derived_chain_preserves_intermediate_txid(clean_db, db_session, correlation_service):
    """Rule D: Multi-hop derivation network_obs -> tx -> address preserves intermediate transaction TXID."""
    ev_file, ing_run = seed_run_and_file(db_session, "derived_chain_test.jsonl")
    txid = "e" * 64
    addr = "1DerivedAddressXXXXXXXXXXXXXXXXxyz"
    now_dt = datetime.now(timezone.utc)

    # 1. Seed blockchain transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="9" * 64,
        block_timestamp=now_dt,
        fee_satoshis=1000,
        fee_btc=0.00001,
        total_input_satoshis=60000,
        total_input_btc=0.0006,
        total_output_satoshis=59000,
        total_output_btc=0.00059,
        input_count=1,
        output_count=1,
        dominant_script_type="p2pkh",
    )
    db_session.add(tx)
    tx_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    # 2. Seed address and association link
    db_session.add(
        BlockchainAddressModel(
            address=addr,
            address_type="p2pkh",
            first_seen=now_dt,
            last_seen=now_dt,
            tx_count=1,
        )
    )
    db_session.add(AddressTransactionModel(address=addr, txid=txid, seen_at=now_dt))
    addr_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "address", addr, 2)

    # 3. Seed network observation for txid
    obs_fp = hashlib.sha256(b"fp_net_derived").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=obs_fp,
        source_observation_id="net_derived_001",
        observation_timestamp=now_dt,
        src_ip="203.0.113.195",
        dst_ip="198.51.100.22",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="DE",
        asn=24940,
        packet_size_bytes=380,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="a" * 64,
    )
    db_session.add(net_obs)
    db_session.flush()
    net_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", obs_fp, 3)

    # 4. Run Rule D
    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_TO_ADDRESS_DERIVED])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 1

    # 5. Verify correlation record preserves intermediate transaction TXID
    corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.NETWORK_TO_ADDRESS_DERIVED.value
        )
    ).scalar_one()

    assert corr.evidence_class == "DERIVED"
    assert corr.relationship_semantics == "DERIVED_LINK_VIA_TRANSACTION"
    assert corr.source_entity_type == "network_observation"
    assert corr.source_entity_id == obs_fp
    assert corr.target_entity_type == "address"
    assert corr.target_entity_id == addr
    # Critical invariant: Intermediate entity TXID is explicitly preserved
    assert corr.intermediate_entity_type == "transaction"
    assert corr.intermediate_entity_id == txid

    # 6. Verify complete provenance roles
    links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == corr.correlation_id
        )
    ).scalars().all()

    assert len(links) == 3
    link_roles = {l.role: l.record_provenance_id for l in links}
    assert link_roles["SOURCE_EVIDENCE"] == net_prov.id
    assert link_roles["TARGET_EVIDENCE"] == addr_prov.id
    assert link_roles["INTERMEDIATE_EVIDENCE"] == tx_prov.id
