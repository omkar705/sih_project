"""Tests for schema mapping and ground-truth isolation.

SIH 26146 — NTRO
"""

from app.ingestion.mappings.mapper import SchemaMapper


def test_alias_resolution():
    raw = {
        "srcIP": "1.2.3.4",
        "dest_ip": "5.6.7.8",
        "tx_hash": "abc",
        "miner_fee": "0.0001",
    }
    mapped, _, _ = SchemaMapper.map_record(raw)
    assert mapped["src_ip"] == "1.2.3.4"
    assert mapped["dst_ip"] == "5.6.7.8"
    assert mapped["txid"] == "abc"
    assert mapped["fee"] == "0.0001"


def test_strict_ground_truth_isolation():
    """Verify that Phase 1 ground truth fields are strictly stripped and never leak into canonical data."""
    raw = {
        "txid": "7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271",
        "timestamp": "2026-03-01T00:00:00Z",
        "total_input": 1.0,
        "total_output": 0.999,
        "fee": 0.001,
        "scenario_id": "rapid_multihop",
        "scenario_category": "suspicious_like",
        "behavioral_label": "peeling_chain_sweep",
        "rationale": "synthetic test rationale",
    }
    mapped, family, _ = SchemaMapper.map_record(raw)

    assert "scenario_id" not in mapped
    assert "scenario_category" not in mapped
    assert "behavioral_label" not in mapped
    assert "rationale" not in mapped
    assert family == "transaction"


def test_schema_family_detection():
    # Unified observation
    obs_raw = {"src_ip": "1.1.1.1", "dst_ip": "2.2.2.2", "src_port": 8333, "input_addresses": "bc1q..."}
    _, fam1, _ = SchemaMapper.map_record(obs_raw)
    assert fam1 == "unified_observation"

    # Network observation
    net_raw = {"src_ip": "1.1.1.1", "dst_ip": "2.2.2.2", "src_port": 8333, "dst_port": 8333}
    _, fam2, _ = SchemaMapper.map_record(net_raw)
    assert fam2 == "network_observation"

    # Transaction
    tx_raw = {"txid": "abc", "total_input": 1.0, "total_output": 0.99}
    _, fam3, _ = SchemaMapper.map_record(tx_raw)
    assert fam3 == "transaction"

    # Transaction input
    in_raw = {"txid": "abc", "input_index": 0, "address": "bc1q..."}
    _, fam4, _ = SchemaMapper.map_record(in_raw)
    assert fam4 == "transaction_input"

    # Transaction output
    out_raw = {"txid": "abc", "output_index": 0, "address": "bc1q..."}
    _, fam5, _ = SchemaMapper.map_record(out_raw)
    assert fam5 == "transaction_output"

    # Address
    addr_raw = {"address": "bc1q...", "tx_count": 5}
    _, fam6, _ = SchemaMapper.map_record(addr_raw)
    assert fam6 == "address"
