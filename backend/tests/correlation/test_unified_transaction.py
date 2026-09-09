"""Rule B tests: Correlating unified telemetry observations with confirmed transactions.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
import uuid
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    UnifiedObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_rule_b_unified_to_transaction_success(clean_db, db_session, correlation_service):
    """Rule B: Unified observation matching confirmed blockchain transaction creates OBSERVED correlation."""
    ev_file, ing_run = seed_run_and_file(db_session, "unified_tx_test.jsonl")
    txid = "c" * 64
    now_dt = datetime.now(timezone.utc)

    # 1. Seed confirmed blockchain transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="4" * 64,
        block_timestamp=now_dt,
        fee_satoshis=1200,
        fee_btc=0.000012,
        total_input_satoshis=80000,
        total_input_btc=0.0008,
        total_output_satoshis=78800,
        total_output_btc=0.000788,
        input_count=1,
        output_count=1,
        dominant_script_type="p2pkh",
    )
    db_session.add(tx)
    db_session.flush()
    tx_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    # 2. Seed unified observation
    obs_id = uuid.uuid4()
    uni_obs = UnifiedObservationModel(
        observation_id=obs_id,
        canonical_content_hash="5" * 64,
        observation_timestamp=now_dt,
        src_ip="198.51.100.1",
        dst_ip="203.0.113.5",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        input_addresses=["1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"],
        output_addresses=["1CounterpartyXXXXXXXXXXXXXXXUWLpVr"],
        amounts_satoshis=[78800],
        total_amount_satoshis=78800,
        total_amount_btc=0.000788,
        fee_satoshis=1200,
        fee_btc=0.000012,
        script_type="p2pkh",
        geo_country="US",
        asn=15169,
        observation_type="mempool_packet",
    )
    db_session.add(uni_obs)
    db_session.flush()
    uni_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "unified_observation", str(obs_id), 2)

    # 3. Run correlation
    req = CorrelationRunRequest(correlation_types=[CorrelationType.UNIFIED_TO_TRANSACTION])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 1
    assert summary.candidates_evaluated == 1

    # 4. Verify correlation record
    corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.UNIFIED_TO_TRANSACTION.value
        )
    ).scalar_one()

    assert corr.evidence_class == "OBSERVED"
    assert corr.relationship_semantics == "OBSERVED_ASSOCIATED_WITH_TX"
    assert corr.source_entity_type == "unified_observation"
    assert corr.source_entity_id == str(obs_id)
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
    assert roles["SOURCE_EVIDENCE"] == uni_prov.id
    assert roles["TARGET_EVIDENCE"] == tx_prov.id
