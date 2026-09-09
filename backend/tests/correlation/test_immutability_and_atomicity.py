"""Tests verifying source evidence immutability and dual-transaction failure atomicity.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Source Evidence Immutability:
   All 8 Phase 3 persistence tables must remain 100% bitwise identical before and after
   correlation runs. Correlation adds derived records only.
2. Failure Atomicity:
   When correlation encounters a failure, all partial correlation relationship writes
   are rolled back atomically, while the correlation_runs audit record survives with
   status=FAILED and the error message preserved.
"""

from datetime import datetime, timezone
import hashlib
from unittest.mock import patch
import uuid
import pytest
from sqlalchemy import func, select

from app.correlation import CorrelationEngineService, CorrelationRunRequest
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def _snapshot_phase3_tables(session) -> dict:
    """Capture row counts and composite content hashes across all 8 Phase 3 persistence tables."""
    tables_to_check = {
        "blockchain_transactions": (BlockchainTransactionModel, BlockchainTransactionModel.txid),
        "transaction_inputs": (TransactionInputModel, TransactionInputModel.id),
        "transaction_outputs": (TransactionOutputModel, TransactionOutputModel.id),
        "blockchain_addresses": (BlockchainAddressModel, BlockchainAddressModel.address),
        "address_transactions": (AddressTransactionModel, AddressTransactionModel.address),
        "network_observations": (NetworkObservationModel, NetworkObservationModel.id),
        "unified_observations": (UnifiedObservationModel, UnifiedObservationModel.observation_id),
        "record_provenance": (RecordProvenanceModel, RecordProvenanceModel.id),
    }

    snapshot = {}
    for table_name, (model_cls, order_col) in tables_to_check.items():
        count = session.execute(select(func.count()).select_from(model_cls)).scalar()
        # Fetch all rows sorted and compute cumulative hash of representation
        rows = session.execute(select(model_cls).order_by(order_col)).scalars().all()
        hasher = hashlib.sha256()
        for r in rows:
            # Hash mapped column values only (ignoring SQLAlchemy ORM relationship caches)
            col_vals = [str(getattr(r, col.name)) for col in r.__table__.columns]
            hasher.update("|".join(col_vals).encode("utf-8"))
        snapshot[table_name] = (count, hasher.hexdigest())

    return snapshot


def test_source_evidence_immutability_before_after(clean_db, db_session, correlation_service):
    """Verify that all 8 Phase 3 persistence tables are 100% unchanged before and after correlation."""
    ev_file, ing_run = seed_run_and_file(db_session, "immutability_test.jsonl")
    txid = "2" * 64
    addr_in = "1AddrInXXXXXXXXXXXXXXXXXXXXXXXXabc"
    addr_out = "1AddrOutXXXXXXXXXXXXXXXXXXXXXXXdef"
    now_dt = datetime.now(timezone.utc)

    # 1. Seed complete multi-layer evidence across all 8 tables
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="3" * 64,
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

    db_session.add(BlockchainAddressModel(address=addr_in, address_type="p2pkh", first_seen=now_dt, last_seen=now_dt, tx_count=1))
    db_session.add(BlockchainAddressModel(address=addr_out, address_type="p2pkh", first_seen=now_dt, last_seen=now_dt, tx_count=1))
    seed_provenance(db_session, ev_file.id, ing_run.id, "address", addr_in, 2)
    seed_provenance(db_session, ev_file.id, ing_run.id, "address", addr_out, 3)

    db_session.add(
        TransactionInputModel(
            txid=txid,
            input_index=0,
            address=addr_in,
            amount_satoshis=50000,
            amount_btc=0.0005,
        )
    )
    db_session.add(
        TransactionOutputModel(
            txid=txid,
            output_index=0,
            address=addr_out,
            amount_satoshis=49000,
            amount_btc=0.00049,
            script_type="p2pkh",
        )
    )
    seed_provenance(db_session, ev_file.id, ing_run.id, "transaction_input", f"{txid}:0", 4)
    seed_provenance(db_session, ev_file.id, ing_run.id, "transaction_output", f"{txid}:0", 5)

    db_session.add(AddressTransactionModel(address=addr_in, txid=txid, seen_at=now_dt))
    db_session.add(AddressTransactionModel(address=addr_out, txid=txid, seen_at=now_dt))

    net_fp = hashlib.sha256(b"immut_net").hexdigest()
    db_session.add(NetworkObservationModel(
        observation_fingerprint=net_fp,
        source_observation_id="net_immut",
        observation_timestamp=now_dt,
        src_ip="198.51.100.5",
        dst_ip="192.0.2.10",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="US",
        asn=13335,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="6" * 64,
    ))
    seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", net_fp, 6)

    uni_id = uuid.uuid4()
    db_session.add(UnifiedObservationModel(
        observation_id=uni_id,
        canonical_content_hash="7" * 64,
        observation_timestamp=now_dt,
        src_ip="198.51.100.5",
        dst_ip="192.0.2.10",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        input_addresses=[addr_in],
        output_addresses=[addr_out],
        amounts_satoshis=[49000],
        total_amount_satoshis=49000,
        total_amount_btc=0.00049,
        fee_satoshis=1000,
        fee_btc=0.00001,
        script_type="p2pkh",
        geo_country="US",
        asn=13335,
        observation_type="mempool_packet",
    ))
    seed_provenance(db_session, ev_file.id, ing_run.id, "unified_observation", str(uni_id), 7)
    db_session.flush()

    # 2. Capture baseline before correlation
    baseline_before = _snapshot_phase3_tables(db_session)

    # 3. Execute full correlation run
    summary = correlation_service.run_correlation(db_session)
    assert summary.status == "SUCCESS"
    assert summary.correlations_created > 0

    # 4. Capture state after correlation
    baseline_after = _snapshot_phase3_tables(db_session)

    # 5. Assert 100% bitwise parity across all 8 Phase 3 persistence tables
    for table_name in baseline_before:
        before_count, before_hash = baseline_before[table_name]
        after_count, after_hash = baseline_after[table_name]
        assert before_count == after_count, f"Table {table_name} count changed: {before_count} -> {after_count}"
        assert before_hash == after_hash, f"Table {table_name} content hash changed: {before_hash} -> {after_hash}"


def test_failure_atomicity_and_audit_survival(clean_db, db_session, correlation_service):
    """When correlation encounters an exception, relationship writes roll back, but audit run survives."""
    ev_file, ing_run = seed_run_and_file(db_session, "failure_test.jsonl")
    txid = "3" * 64
    now_dt = datetime.now(timezone.utc)

    # Seed transaction
    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="8" * 64,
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
    db_session.flush()

    # Simulate an error during persist_correlations
    simulated_error = RuntimeError("Database write error during correlation staging")

    with patch.object(correlation_service.repo, "persist_correlations", side_effect=simulated_error):
        summary = correlation_service.run_correlation(db_session, raise_on_failure=False)

    # 1. Audit run survives and documents the failure
    assert summary.status == "FAILED"
    assert "Database write error" in summary.error_message

    run_record = db_session.execute(
        select(CorrelationRunModel).where(CorrelationRunModel.id == summary.run_id)
    ).scalar_one()

    assert run_record.status == "FAILED"
    assert run_record.completed_at is not None
    assert run_record.duration_ms is not None
    assert "Database write error" in run_record.error_message

    # 2. Zero relationship records persisted (atomic rollback of relationship writes)
    corr_count = db_session.execute(select(func.count(EvidenceCorrelationModel.id))).scalar()
    link_count = db_session.execute(select(func.count(CorrelationEvidenceLinkModel.id))).scalar()

    assert corr_count == 0
    assert link_count == 0
