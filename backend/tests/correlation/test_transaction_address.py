"""Rule C tests: Differentiating transaction input vs output address relationships.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Key Invariants:
- SPENT_FROM_INPUT_ADDRESS is explicitly distinct from RECEIVED_TO_OUTPUT_ADDRESS.
- Evidence-backed UTXO relationships MUST NOT imply:
  - address ownership
  - person identity
  - IP ownership
  - sender identity
  - recipient identity
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_rule_c_input_and_output_explicitly_distinct(clean_db, db_session, correlation_service):
    """Rule C: Differentiates SPENT_FROM_INPUT_ADDRESS from RECEIVED_TO_OUTPUT_ADDRESS with zero attribution."""
    ev_file, ing_run = seed_run_and_file(db_session, "tx_addr_test.jsonl")
    txid = "d" * 64
    in_addr = "1InputAddressXXXXXXXXXXXXXXXXXabc"
    out_addr = "1OutputAddressXXXXXXXXXXXXXXXXdef"
    now_dt = datetime.now(timezone.utc)

    # 1. Seed transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="6" * 64,
        block_timestamp=now_dt,
        fee_satoshis=1500,
        fee_btc=0.000015,
        total_input_satoshis=100000,
        total_input_btc=0.001,
        total_output_satoshis=98500,
        total_output_btc=0.000985,
        input_count=1,
        output_count=1,
        dominant_script_type="p2wpkh",
    )
    db_session.add(tx)
    db_session.flush()
    tx_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)

    # 2. Seed input address and input row
    db_session.add(
        BlockchainAddressModel(
            address=in_addr,
            address_type="p2wpkh",
            first_seen=now_dt,
            last_seen=now_dt,
            tx_count=1,
        )
    )
    tx_in = TransactionInputModel(
        txid=txid,
        input_index=0,
        prev_txid="b" * 64,
        prev_output_index=0,
        address=in_addr,
        amount_satoshis=100000,
        amount_btc=0.001,
    )
    db_session.add(tx_in)
    db_session.flush()
    in_addr_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "address", in_addr, 2)
    in_row_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction_input", f"{txid}:0", 3)

    # 3. Seed output address and output row
    db_session.add(
        BlockchainAddressModel(
            address=out_addr,
            address_type="p2wpkh",
            first_seen=now_dt,
            last_seen=now_dt,
            tx_count=1,
        )
    )
    tx_out = TransactionOutputModel(
        txid=txid,
        output_index=0,
        address=out_addr,
        amount_satoshis=98500,
        amount_btc=0.000985,
        script_type="p2wpkh",
    )
    db_session.add(tx_out)
    db_session.flush()
    out_addr_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "address", out_addr, 4)
    out_row_prov = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction_output", f"{txid}:0", 5)

    # 4. Run correlation for C1 and C2
    req = CorrelationRunRequest(
        correlation_types=[
            CorrelationType.TRANSACTION_INPUT_ADDRESS,
            CorrelationType.TRANSACTION_OUTPUT_ADDRESS,
        ]
    )
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 2
    assert summary.counts_by_type[CorrelationType.TRANSACTION_INPUT_ADDRESS.value] == 1
    assert summary.counts_by_type[CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value] == 1

    # 5. Verify input correlation semantics
    in_corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.TRANSACTION_INPUT_ADDRESS.value
        )
    ).scalar_one()

    assert in_corr.relationship_semantics == "SPENT_FROM_INPUT_ADDRESS"
    assert in_corr.source_entity_type == "transaction"
    assert in_corr.source_entity_id == txid
    assert in_corr.target_entity_type == "address"
    assert in_corr.target_entity_id == in_addr

    # Verify input provenance links
    in_links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == in_corr.correlation_id
        )
    ).scalars().all()
    # Expect 3 links: tx (SOURCE), tx_in (SOURCE), address (TARGET)
    assert len(in_links) == 3
    source_prov_ids = {l.record_provenance_id for l in in_links if l.role == "SOURCE_EVIDENCE"}
    target_prov_ids = {l.record_provenance_id for l in in_links if l.role == "TARGET_EVIDENCE"}
    assert tx_prov.id in source_prov_ids
    assert in_row_prov.id in source_prov_ids
    assert in_addr_prov.id in target_prov_ids

    # 6. Verify output correlation semantics
    out_corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value
        )
    ).scalar_one()

    assert out_corr.relationship_semantics == "RECEIVED_TO_OUTPUT_ADDRESS"
    assert out_corr.source_entity_type == "transaction"
    assert out_corr.source_entity_id == txid
    assert out_corr.target_entity_type == "address"
    assert out_corr.target_entity_id == out_addr

    # Verify output provenance links
    out_links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == out_corr.correlation_id
        )
    ).scalars().all()
    # Expect 3 links: tx (SOURCE), tx_out (SOURCE), address (TARGET)
    assert len(out_links) == 3
    source_prov_ids_out = {l.record_provenance_id for l in out_links if l.role == "SOURCE_EVIDENCE"}
    target_prov_ids_out = {l.record_provenance_id for l in out_links if l.role == "TARGET_EVIDENCE"}
    assert tx_prov.id in source_prov_ids_out
    assert out_row_prov.id in source_prov_ids_out
    assert out_addr_prov.id in target_prov_ids_out

    # 7. Explicit non-attribution invariant verification:
    # Ensure no attributive columns or claims exist on the models
    assert not hasattr(in_corr, "owner")
    assert not hasattr(in_corr, "sender_person_id")
    assert not hasattr(out_corr, "recipient_person_id")
