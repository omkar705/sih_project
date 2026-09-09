"""Tests for canonical serialization and deterministic SHA-256 hashing in Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifications:
- TEST-F01: Deterministic feature generation
- TEST-F02: Canonical feature-result hash determinism
- TEST-F03: Evidence sensitivity
- TEST-F04: Parameter sensitivity
- TEST-F05: Feature-version sensitivity
- TEST-F06: Feature-definition / algorithm sensitivity
- TEST-F24: Rounding determinism (6 decimal places)
- TEST-F35: Deterministic JSONB representation
- Volatile execution metadata exclusion
"""

import uuid
from app.feature.canonical import (
    canonical_json_dump,
    compute_canonical_feature_result_hash,
    compute_deterministic_feature_key,
)
from app.feature.models import BehavioralFeatureRecord


def _make_dummy_record(
    entity_id: str = "ip:192.0.2.1",
    entity_type: str = "IP",
    obs_count: int = 5,
    satoshis: int | None = None,
    ratio: float = 0.5,
    version: str = "1.0.0",
) -> BehavioralFeatureRecord:
    feature_values = {
        "raw_observation_count": obs_count,
        "graph_observed_edge_ratio": ratio,
    }
    if satoshis is not None:
        feature_values["raw_total_output_satoshis"] = satoshis

    dkey = compute_deterministic_feature_key(
        entity_type=entity_type,
        entity_id=entity_id,
        feature_set_version=version,
        feature_values=feature_values,
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=["net1"],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=["corr1"],
        supporting_temporal_finding_ids=["temp1"],
        supporting_provenance_ids=[101, 102],
    )

    return BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=uuid.uuid4(),
        entity_type=entity_type,
        entity_id=entity_id,
        feature_set_version=version,
        activity_count=obs_count,
        total_satoshis=satoshis,
        graph_degree=2,
        temporal_burst_count=1,
        motif_count=0,
        correlation_count=1,
        feature_values=feature_values,
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=["net1"],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=["corr1"],
        supporting_temporal_finding_ids=["temp1"],
        supporting_provenance_ids=[101, 102],
        deterministic_feature_key=dkey,
    )


def test_deterministic_feature_key_consistency():
    """TEST-F01: Verify that identical inputs always produce identical feature keys."""
    key1 = compute_deterministic_feature_key(
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        feature_set_version="1.0.0",
        feature_values={"raw_observation_count": 5, "raw_distinct_ports": 2},
        supporting_transaction_ids=["tx_b", "tx_a"],
        supporting_network_observation_ids=["net2", "net1"],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=["c1"],
        supporting_temporal_finding_ids=["t1"],
        supporting_provenance_ids=[200, 100],
    )

    # Re-order lists to test sorting independence
    key2 = compute_deterministic_feature_key(
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        feature_set_version="1.0.0",
        feature_values={"raw_distinct_ports": 2, "raw_observation_count": 5},
        supporting_transaction_ids=["tx_a", "tx_b"],
        supporting_network_observation_ids=["net1", "net2"],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=["c1"],
        supporting_temporal_finding_ids=["t1"],
        supporting_provenance_ids=[100, 200],
    )

    assert key1 == key2
    assert len(key1) == 64


def test_canonical_result_hash_reproducibility():
    """TEST-F02: Verify that identical runs produce byte-for-byte identical result hashes."""
    r1 = _make_dummy_record(entity_id="ip:192.0.2.1")
    r2 = _make_dummy_record(entity_id="tx:abcd" + "0" * 60, entity_type="TRANSACTION")

    params = {"batch_size": 1000, "window_seconds": 60.0}
    scope = {"start_time": "2026-03-15T00:00:00Z", "end_time": "2026-03-15T12:00:00Z"}

    hash1 = compute_canonical_feature_result_hash(
        feature_set_version="1.0.0",
        algorithm_version="1.0.0",
        parameters=params,
        input_scope=scope,
        records=[r1, r2],
    )

    # Reverse input order of records - sorting by (entity_type, entity_id) should yield same hash
    hash2 = compute_canonical_feature_result_hash(
        feature_set_version="1.0.0",
        algorithm_version="1.0.0",
        parameters=params,
        input_scope=scope,
        records=[r2, r1],
    )

    assert hash1 == hash2
    assert len(hash1) == 64


def test_evidence_sensitivity_alters_hash():
    """TEST-F03: Modifying an underlying feature value changes the canonical result hash."""
    r_base = _make_dummy_record(obs_count=5)
    r_modified = _make_dummy_record(obs_count=6)

    params = {"batch_size": 1000}
    scope = {}

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", params, scope, [r_base])
    h2 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", params, scope, [r_modified])

    assert h1 != h2


def test_parameter_sensitivity_alters_hash():
    """TEST-F04: Changing analysis parameters alters the canonical result hash."""
    r = _make_dummy_record()
    scope = {}

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {"batch_size": 1000}, scope, [r])
    h2 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {"batch_size": 500}, scope, [r])

    assert h1 != h2


def test_version_sensitivity_alters_hash():
    """TEST-F05: Bumping feature_set_version alters the canonical result hash."""
    r_v1 = _make_dummy_record(version="1.0.0")
    r_v2 = _make_dummy_record(version="2.0.0")

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r_v1])
    h2 = compute_canonical_feature_result_hash("2.0.0", "1.0.0", {}, {}, [r_v2])

    assert h1 != h2


def test_definition_sensitivity_alters_hash():
    """TEST-F06: Bumping algorithm_version alters the canonical result hash."""
    r = _make_dummy_record()

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r])
    h2 = compute_canonical_feature_result_hash("1.0.0", "1.1.0", {}, {}, [r])

    assert h1 != h2


def test_rounding_determinism_6_decimal_places():
    """TEST-F24: Verify that floating point values are rounded to 6 decimal places."""
    r1 = _make_dummy_record(ratio=0.123456789)
    r2 = _make_dummy_record(ratio=0.123456888)  # Both round to 0.123457

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r1])
    h2 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r2])

    assert h1 == h2


def test_deterministic_jsonb_serialization():
    """TEST-F35: Verify compact canonical JSON dumping with sorted keys."""
    data = {"b": 2, "a": 1, "c": [3, 2, 1]}
    dump1 = canonical_json_dump(data)
    dump2 = canonical_json_dump({"c": [3, 2, 1], "a": 1, "b": 2})

    assert dump1 == '{"a":1,"b":2,"c":[3,2,1]}'
    assert dump1 == dump2


def test_volatile_metadata_exclusion():
    """Verify that changing volatile execution metadata does NOT alter result hash."""
    r1 = _make_dummy_record()
    r2 = _make_dummy_record()
    # Different run IDs and record IDs
    r2.id = uuid.uuid4()
    r2.feature_run_id = uuid.uuid4()
    r2.deterministic_feature_key = r1.deterministic_feature_key

    h1 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r1])
    h2 = compute_canonical_feature_result_hash("1.0.0", "1.0.0", {}, {}, [r2])

    assert h1 == h2
