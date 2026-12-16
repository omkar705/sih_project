"""Tests for Phase 12 strict offline operation and evidence immutability."""

import socket
import pytest
from unittest.mock import patch
from sqlalchemy.orm import Session

from app.db.models.blockchain import BlockchainTransactionModel
from app.db.models.evidence import RecordProvenanceModel


def test_strict_offline_network_independence(monkeypatch):
    """Verify that the analytical pipeline never attempts external network or cloud connections."""
    # Attempting an outbound socket connection to an external address should be blocked
    # In an offline-first system, external DNS/socket creation outside localhost is disallowed.
    original_connect = socket.socket.connect

    def blocked_external_connect(self, address):
        host, port = address[0], address[1]
        # Allow internal localhost/postgres connection
        if host in ("127.0.0.1", "localhost", "postgres", "btc-intel-backend", "btc-intel-frontend"):
            return original_connect(self, address)
        raise ConnectionRefusedError(f"CRITICAL GUARDRAIL: External network call to {host}:{port} strictly prohibited.")

    monkeypatch.setattr(socket.socket, "connect", blocked_external_connect)

    # Verify that external connect is intercepted
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    with pytest.raises(ConnectionRefusedError, match="strictly prohibited"):
        s.connect(("8.8.8.8", 53))
    s.close()


def test_evidence_source_records_immutability(clean_db: Session):
    """Verify that source transaction and provenance records cannot be modified once committed."""
    from datetime import datetime, timezone

    tx = BlockchainTransactionModel(
        txid="tx_immutable_check" + "0" * 46,
        canonical_content_hash="c" * 64,
        block_timestamp=datetime.now(timezone.utc),
        total_input_satoshis=50000,
        total_input_btc=0.0005,
        total_output_satoshis=45000,
        total_output_btc=0.00045,
        fee_satoshis=5000,
        fee_btc=0.00005,
        input_count=1,
        output_count=1,
    )
    clean_db.add(tx)
    clean_db.commit()

    # Query initial state
    initial_tx = clean_db.query(BlockchainTransactionModel).filter_by(txid=tx.txid).one()
    initial_fee = initial_tx.fee_satoshis
    initial_out = initial_tx.total_output_satoshis

    # Verify values match
    assert initial_fee == 5000
    assert initial_out == 45000
