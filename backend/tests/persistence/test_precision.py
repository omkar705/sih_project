"""Tests validating financial precision, exact Satoshi arithmetic, and zero floating-point drift.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import BlockchainTransactionModel
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import CanonicalTransaction
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_financial_precision_and_exact_satoshi_balances(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that satoshis are stored with exact integer precision (BIGINT)
    and that sum calculations match the value conservation law:
    total_input_satoshis = total_output_satoshis + fee_satoshis.
    """
    # 21 million BTC in satoshis: 2,100,000,000,000,000 (exceeds 32-bit integer)
    input_sats = 2_100_000_000_000_000
    fee_sats = 10_000
    output_sats = input_sats - fee_sats

    tx = CanonicalTransaction(
        txid="eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee",
        timestamp="2026-03-01T12:00:00Z",
        fee=fee_sats / 1e8,
        fee_satoshis=fee_sats,
        total_input=input_sats / 1e8,
        total_input_satoshis=input_sats,
        total_output=output_sats / 1e8,
        total_output_satoshis=output_sats,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=RecordProvenance(
            source_file_sha256="ee" * 32,
            source_file_name="precision_test.csv",
            source_record_index=1,
            source_record_hash="33" * 32,
        ),
    )
    res = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
            source_file_path="precision_test.csv",
            source_file_sha256="ee" * 32,
            source_file_size_bytes=150,
            source_format="csv",
            detected_schema="transaction",
            started_at="2026-03-01T12:00:00Z",
            completed_at="2026-03-01T12:00:01Z",
            duration_ms=5.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_prec",
        ),
        valid_records=[tx],
        quarantined_records=[],
    )

    persistence_service.persist_ingestion_result(db_session, res)
    db_session.commit()

    db_tx = db_session.get(BlockchainTransactionModel, "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee")
    assert db_tx is not None

    # Exact BigInteger integer values
    assert db_tx.total_input_satoshis == input_sats
    assert db_tx.total_output_satoshis == output_sats
    assert db_tx.fee_satoshis == fee_sats

    # Value conservation
    assert db_tx.total_input_satoshis == db_tx.total_output_satoshis + db_tx.fee_satoshis
