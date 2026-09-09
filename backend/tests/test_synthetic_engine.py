"""Automated test suite for the Phase 1 Synthetic Dataset Engine.

Verifies:
1. Deterministic reproducibility (identical hashes with same seed)
2. Seed diversity (different seed produces different dataset)
3. Schema completeness
4. Transaction financial value conservation
5. Valid IP addresses
6. Valid port boundaries
7. Valid ISO-8601 timestamps
8. Ground truth separation from observations
9. Scenario diversity (all 11 scenarios present)
10. Validation engine corruption detection
11. Manifest generation and hash verification
12. Strict offline execution (zero outbound socket connections)
"""

import hashlib
import ipaddress
import json
import os
import socket
from datetime import datetime
import pandas as pd
import pytest

from app.synthetic.config import GeneratorConfig, ScenarioWeightConfig
from app.synthetic.generate import generate_dataset
from app.synthetic.manifest import compute_file_sha256
from app.synthetic.validation import validate_dataset, DatasetValidationError


@pytest.fixture
def minimal_config(tmp_path):
    """Fixture providing small dataset configuration for rapid test execution."""
    out_dir = str(tmp_path / "gen_test")
    weights = ScenarioWeightConfig(
        normal_low_frequency_count=3,
        exchange_high_volume_count=1,
        normal_fan_out_count=1,
        normal_fan_in_count=1,
        burst_activity_count=1,
        rapid_multihop_count=1,
        high_fan_in_count=1,
        high_fan_out_count=1,
        layering_chain_count=1,
        coordinated_activity_count=1,
        unusual_temporal_association_count=1,
    )
    return GeneratorConfig(
        seed=42,
        output_dir=out_dir,
        time_window_hours=24.0,
        scenario_weights=weights,
        ambient_network_observation_count=5,
    )


def test_deterministic_reproducibility(tmp_path):
    """Test 1: Same seed and config must produce byte-for-byte identical files and SHA-256 hashes."""
    dir1 = str(tmp_path / "run1")
    dir2 = str(tmp_path / "run2")

    config1 = GeneratorConfig(seed=12345, output_dir=dir1, time_window_hours=12.0)
    config2 = GeneratorConfig(seed=12345, output_dir=dir2, time_window_hours=12.0)

    generate_dataset(config1)
    generate_dataset(config2)

    files_to_check = [
        "transactions.csv",
        "transaction_inputs.csv",
        "transaction_outputs.csv",
        "network_observations.csv",
        "addresses.csv",
        "observations.csv",
        "ground_truth.csv",
    ]

    for fname in files_to_check:
        p1 = os.path.join(dir1, fname)
        p2 = os.path.join(dir2, fname)
        hash1 = compute_file_sha256(p1)
        hash2 = compute_file_sha256(p2)
        assert hash1 == hash2, f"Determinism failure on {fname}: {hash1} != {hash2}"


def test_seed_diversity(tmp_path):
    """Test 2: Different seeds must produce different transaction IDs and file contents."""
    dir1 = str(tmp_path / "seed_a")
    dir2 = str(tmp_path / "seed_b")

    config1 = GeneratorConfig(seed=42, output_dir=dir1, time_window_hours=6.0)
    config2 = GeneratorConfig(seed=99, output_dir=dir2, time_window_hours=6.0)

    generate_dataset(config1)
    generate_dataset(config2)

    df1 = pd.read_csv(os.path.join(dir1, "transactions.csv"))
    df2 = pd.read_csv(os.path.join(dir2, "transactions.csv"))

    # The sets of generated TXIDs should be completely disjoint
    overlap = set(df1["txid"]).intersection(set(df2["txid"]))
    assert len(overlap) == 0, f"Unexpected TXID overlap between different seeds: {overlap}"


def test_schema_completeness(minimal_config):
    """Test 3: Verify all generated CSV files contain required columns."""
    result = generate_dataset(minimal_config)
    out_dir = minimal_config.output_dir

    # 1. Transactions schema
    tx_df = pd.read_csv(os.path.join(out_dir, "transactions.csv"))
    expected_tx_cols = {"txid", "timestamp", "fee", "total_input", "total_output", "input_count", "output_count", "script_type", "scenario_id"}
    assert expected_tx_cols.issubset(set(tx_df.columns))

    # 2. Inputs schema
    in_df = pd.read_csv(os.path.join(out_dir, "transaction_inputs.csv"))
    expected_in_cols = {"txid", "input_index", "address", "amount", "amount_satoshis", "prev_txid", "prev_output_index"}
    assert expected_in_cols.issubset(set(in_df.columns))

    # 3. Outputs schema
    out_df = pd.read_csv(os.path.join(out_dir, "transaction_outputs.csv"))
    expected_out_cols = {"txid", "output_index", "address", "amount", "amount_satoshis", "script_type"}
    assert expected_out_cols.issubset(set(out_df.columns))

    # 4. Network Observations schema
    net_df = pd.read_csv(os.path.join(out_dir, "network_observations.csv"))
    expected_net_cols = {"observation_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port", "txid", "geo_country", "asn"}
    assert expected_net_cols.issubset(set(net_df.columns))

    # 5. Unified observations schema
    uni_df = pd.read_csv(os.path.join(out_dir, "observations.csv"))
    expected_uni_cols = {"observation_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port", "txid", "input_addresses", "output_addresses", "amounts", "total_amount", "fee", "script_type", "geo_country", "asn"}
    assert expected_uni_cols.issubset(set(uni_df.columns))


def test_transaction_value_conservation(minimal_config):
    """Test 4: Verify Bitcoin conservation laws: sum(inputs) >= sum(outputs) + fee and no negative amounts."""
    generate_dataset(minimal_config)
    out_dir = minimal_config.output_dir

    tx_df = pd.read_csv(os.path.join(out_dir, "transactions.csv"))
    in_df = pd.read_csv(os.path.join(out_dir, "transaction_inputs.csv"))
    out_df = pd.read_csv(os.path.join(out_dir, "transaction_outputs.csv"))

    # Assert non-negativity
    assert (tx_df["fee"] >= 0).all(), "Negative fee found"
    assert (in_df["amount"] > 0).all(), "Non-positive input amount found"
    assert (out_df["amount"] > 0).all(), "Non-positive output amount found"

    in_sums = in_df.groupby("txid")["amount"].sum().to_dict()
    out_sums = out_df.groupby("txid")["amount"].sum().to_dict()

    for _, row in tx_df.iterrows():
        tx = row["txid"]
        fee = row["fee"]
        tot_in = in_sums[tx]
        tot_out = out_sums[tx]
        # Precise equality to 7 decimal places
        assert abs(round(tot_in - (tot_out + fee), 7)) <= 1e-6, f"Value conservation violated on {tx}"


def test_valid_ip_addresses(minimal_config):
    """Test 5: Verify all network source and destination IPs are structurally valid."""
    generate_dataset(minimal_config)
    net_df = pd.read_csv(os.path.join(minimal_config.output_dir, "network_observations.csv"))

    for ip_val in net_df["src_ip"]:
        ip_obj = ipaddress.ip_address(ip_val)
        assert isinstance(ip_obj, ipaddress.IPv4Address)

    for ip_val in net_df["dst_ip"]:
        ip_obj = ipaddress.ip_address(ip_val)
        assert isinstance(ip_obj, ipaddress.IPv4Address)


def test_valid_port_ranges(minimal_config):
    """Test 6: Verify all network observation ports are within 1 to 65535."""
    generate_dataset(minimal_config)
    net_df = pd.read_csv(os.path.join(minimal_config.output_dir, "network_observations.csv"))

    assert ((net_df["src_port"] >= 1) & (net_df["src_port"] <= 65535)).all()
    assert ((net_df["dst_port"] >= 1) & (net_df["dst_port"] <= 65535)).all()


def test_valid_timestamps(minimal_config):
    """Test 7: Verify all timestamps are valid ISO-8601 strings within expected window."""
    generate_dataset(minimal_config)
    tx_df = pd.read_csv(os.path.join(minimal_config.output_dir, "transactions.csv"))

    for ts in tx_df["timestamp"]:
        dt = datetime.fromisoformat(ts)
        assert dt.year == 2026


def test_ground_truth_separation(minimal_config):
    """Test 8: Verify ground truth is stored separately and never included in analytical observation CSVs."""
    generate_dataset(minimal_config)
    out_dir = minimal_config.output_dir

    # Ground truth file must exist and contain records
    gt_file = os.path.join(out_dir, "ground_truth.csv")
    assert os.path.exists(gt_file)
    gt_df = pd.read_csv(gt_file)
    assert len(gt_df) > 0
    assert "behavioral_label" in gt_df.columns
    assert "scenario_category" in gt_df.columns
    assert "rationale" in gt_df.columns

    # Analytical observation files must NOT contain ground truth label columns
    forbidden_cols = {"scenario_category", "behavioral_label", "rationale", "ground_truth"}
    for fname in ["observations.csv", "network_observations.csv", "transactions.csv"]:
        df = pd.read_csv(os.path.join(out_dir, fname))
        overlap = set(df.columns).intersection(forbidden_cols)
        assert len(overlap) == 0, f"Forbidden ground truth columns leaked into {fname}: {overlap}"


def test_scenario_diversity(minimal_config):
    """Test 9: Verify all 11 required behavioral scenarios are generated."""
    generate_dataset(minimal_config)
    tx_df = pd.read_csv(os.path.join(minimal_config.output_dir, "transactions.csv"))
    scenarios_in_data = set(tx_df["scenario_id"].unique())

    expected_scenarios = {
        "normal_low_frequency",
        "exchange_high_volume",
        "normal_fan_out",
        "normal_fan_in",
        "burst_activity",
        "rapid_multihop",
        "high_fan_in",
        "high_fan_out",
        "layering_chain",
        "coordinated_activity",
        "unusual_temporal_association",
    }

    missing = expected_scenarios - scenarios_in_data
    assert len(missing) == 0, f"Missing scenarios: {missing}"


def test_validation_engine_corruption_detection(minimal_config):
    """Test 10: Verify the validation engine catches intentionally corrupted data and raises DatasetValidationError."""
    generate_dataset(minimal_config)
    out_dir = minimal_config.output_dir

    tx_df = pd.read_csv(os.path.join(out_dir, "transactions.csv"))
    in_df = pd.read_csv(os.path.join(out_dir, "transaction_inputs.csv"))
    out_df = pd.read_csv(os.path.join(out_dir, "transaction_outputs.csv"))
    net_df = pd.read_csv(os.path.join(out_dir, "network_observations.csv"))
    addr_df = pd.read_csv(os.path.join(out_dir, "addresses.csv"))

    # Corrupt 1: Negative fee
    corrupt_tx = tx_df.copy()
    corrupt_tx.loc[0, "fee"] = -0.5
    with pytest.raises(DatasetValidationError) as excinfo:
        validate_dataset(corrupt_tx, in_df, out_df, net_df, addr_df)
    assert any("Negative transaction fee" in d for d in excinfo.value.defects)

    # Corrupt 2: Invalid IP syntax
    corrupt_net = net_df.copy()
    corrupt_net.loc[0, "src_ip"] = "999.999.999.999"
    with pytest.raises(DatasetValidationError) as excinfo:
        validate_dataset(tx_df, in_df, out_df, corrupt_net, addr_df)
    assert any("Invalid IP address syntax" in d for d in excinfo.value.defects)

    # Corrupt 3: Broken referential integrity (input references non-existent TXID)
    corrupt_in = in_df.copy()
    corrupt_in.loc[0, "txid"] = "deadbeef" * 8
    with pytest.raises(DatasetValidationError) as excinfo:
        validate_dataset(tx_df, corrupt_in, out_df, net_df, addr_df)
    assert any("Inputs reference non-existent transactions" in d for d in excinfo.value.defects)


def test_manifest_generation(minimal_config):
    """Test 11: Verify dataset_manifest.json is created with accurate counts and SHA-256 hashes."""
    generate_dataset(minimal_config)
    out_dir = minimal_config.output_dir
    manifest_path = os.path.join(out_dir, "dataset_manifest.json")
    assert os.path.exists(manifest_path)

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert manifest["seed"] == minimal_config.seed
    assert manifest["dataset_version"] == "1.0.0"
    assert manifest["validation_status"]["status"] == "PASSED"
    assert "scientific_disclaimer" in manifest
    assert "file_hashes" in manifest

    # Check hash matching on transactions.csv
    actual_hash = compute_file_sha256(os.path.join(out_dir, "transactions.csv"))
    assert manifest["file_hashes"]["transactions"] == actual_hash


def test_strict_offline_operation(tmp_path, monkeypatch):
    """Test 12: Verify dataset engine executes fully offline without opening any network sockets."""
    def guarded_connect(*args, **kwargs):
        raise RuntimeError("Online socket connection attempt detected! Strict offline boundary violated.")

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)

    out_dir = str(tmp_path / "offline_test")
    config = GeneratorConfig(seed=777, output_dir=out_dir, time_window_hours=4.0)
    result = generate_dataset(config)

    assert result["validation_status"]["status"] == "PASSED"
    assert os.path.exists(os.path.join(out_dir, "observations.csv"))
