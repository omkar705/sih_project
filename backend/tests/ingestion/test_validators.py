"""Tests for record-family-aware 4-tier validation engine.

SIH 26146 — NTRO
"""

from app.ingestion.models.quarantine import ErrorCode
from app.ingestion.validators.base import ValidationContext
from app.ingestion.validators.cross_record import CrossRecordValidator
from app.ingestion.validators.semantic import SemanticValidator
from app.ingestion.validators.structural import StructuralValidator
from app.ingestion.validators.syntactic import SyntacticValidator


def _make_context(family: str) -> ValidationContext:
    return ValidationContext(
        record_family=family,
        record_index=1,
        source_file_name="test.csv",
        source_file_sha256="abc",
        raw_snippet="",
        raw_data={},
    )


def test_syntactic_validation_by_family():
    validator = SyntacticValidator()

    # Valid transaction record
    tx_valid = {
        "txid": "abc", "timestamp": "2026-03-01T00:00:00Z", "fee": 0.001,
        "total_input": 1.0, "total_output": 0.999, "input_count": 1,
        "output_count": 1, "script_type": "P2WPKH",
    }
    assert validator.validate(tx_valid, _make_context("transaction")).is_valid

    # Missing mandatory field 'total_output'
    tx_missing = dict(tx_valid)
    del tx_missing["total_output"]
    res = validator.validate(tx_missing, _make_context("transaction"))
    assert not res.is_valid
    assert any(d.error_code == ErrorCode.ERR_MISSING_REQUIRED_FIELD for d in res.defects)

    # Network observation missing dst_port
    net_missing = {"observation_id": "1", "timestamp": "2026-03-01T00:00:00Z", "src_ip": "1.1.1.1"}
    res_net = validator.validate(net_missing, _make_context("network_observation"))
    assert not res_net.is_valid
    assert any(d.field_name == "dst_port" for d in res_net.defects)


def test_structural_validation():
    validator = StructuralValidator()

    # Bad IP syntax
    bad_ip = {"src_ip": "999.1.1.1", "dst_ip": "10.0.0.1", "src_port": 8333, "dst_port": 8333}
    res_ip = validator.validate(bad_ip, _make_context("network_observation"))
    assert not res_ip.is_valid
    assert any(d.error_code == ErrorCode.ERR_INVALID_IP_SYNTAX for d in res_ip.defects)

    # Bad port bounds
    bad_port = {"src_ip": "10.0.0.1", "dst_ip": "10.0.0.2", "src_port": 70000, "dst_port": 0}
    res_port = validator.validate(bad_port, _make_context("network_observation"))
    assert not res_port.is_valid
    assert any(d.error_code == ErrorCode.ERR_PORT_OUT_OF_BOUNDS for d in res_port.defects)

    # Bad TXID hex pattern
    bad_txid = {"txid": "not_hex_64_characters_long"}
    res_txid = validator.validate(bad_txid, _make_context("transaction"))
    assert not res_txid.is_valid
    assert any(d.error_code == ErrorCode.ERR_INVALID_TXID_FORMAT for d in res_txid.defects)


def test_family_aware_semantic_validation():
    validator = SemanticValidator()

    # 1. Transaction financial conservation: valid
    tx_balanced = {
        "txid": "abc",
        "timestamp": "2026-03-01T00:00:00Z",
        "total_input": 1.0,
        "total_output": 0.999,
        "fee": 0.001,
    }
    assert validator.validate(tx_balanced, _make_context("transaction")).is_valid

    # 2. Transaction financial conservation: VIOLATED
    tx_unbalanced = {
        "txid": "abc",
        "timestamp": "2026-03-01T00:00:00Z",
        "total_input": 1.0,
        "total_output": 0.5,
        "fee": 0.001,  # In(1.0) != Out(0.5) + Fee(0.001)
    }
    res_unbal = validator.validate(tx_unbalanced, _make_context("transaction"))
    assert not res_unbal.is_valid
    assert any(d.error_code == ErrorCode.ERR_VALUE_CONSERVATION_VIOLATED for d in res_unbal.defects)

    # 3. Network observation: MUST NOT be subjected to transaction conservation
    net_obs = {
        "src_ip": "1.1.1.1",
        "dst_ip": "2.2.2.2",
        "timestamp": "2026-03-01T00:00:00Z",
    }
    # Passes without amounts or conservation defects
    assert validator.validate(net_obs, _make_context("network_observation")).is_valid

    # 4. Single transaction input UTXO: MUST NOT be subjected to transaction conservation
    tx_input = {
        "txid": "abc",
        "input_index": 0,
        "address": "bc1q...",
        "amount": 0.5,
    }
    assert validator.validate(tx_input, _make_context("transaction_input")).is_valid

    # 5. Negative amounts rejected across all families
    neg_rec = {"amount": -0.5, "fee": -0.001, "timestamp": "2026-03-01T00:00:00Z"}
    res_neg = validator.validate(neg_rec, _make_context("transaction_input"))
    assert not res_neg.is_valid
    assert any(d.error_code == ErrorCode.ERR_NEGATIVE_AMOUNT for d in res_neg.defects)

    # 6. Timestamp prior to Bitcoin Genesis block (2009-01-03)
    pre_genesis = {"timestamp": "2008-10-31T00:00:00Z"}
    res_genesis = validator.validate(pre_genesis, _make_context("transaction"))
    assert not res_genesis.is_valid
    assert any(d.error_code == ErrorCode.ERR_TIMESTAMP_OUT_OF_BOUNDS for d in res_genesis.defects)


def test_batch_duplicate_validation():
    validator = CrossRecordValidator()
    ctx_tx = _make_context("transaction")

    tx1 = {"txid": "7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271"}
    assert validator.validate(tx1, ctx_tx).is_valid

    # Duplicate TXID in same batch
    tx1_dupe = dict(tx1)
    res_dupe = validator.validate(tx1_dupe, ctx_tx)
    assert not res_dupe.is_valid
    assert any(d.error_code == ErrorCode.ERR_DUPLICATE_RECORD for d in res_dupe.defects)
