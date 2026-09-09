"""Tests for deterministic serialization, priority keys, and run hashes."""

from app.intelligence.canonical import (
    canonical_json,
    compute_canonical_run_hash,
    compute_deterministic_priority_key,
    compute_sha256,
)


def test_canonical_json_sorting_and_float_rounding():
    """Verify that canonical JSON sorts dictionary keys and formats floats deterministically."""
    data1 = {"z": 1.12345678, "a": "hello", "m": [3, 2, 1]}
    data2 = {"a": "hello", "m": [3, 2, 1], "z": 1.12345678}

    s1 = canonical_json(data1)
    s2 = canonical_json(data2)

    assert s1 == s2
    # Verify key order: "a", "m", "z"
    assert s1.startswith('{"a":"hello","m":[3,2,1],"z":1.123457}')


def test_deterministic_priority_key_reproducibility():
    """Verify that identical inputs produce identical deterministic SHA-256 priority keys."""
    key1 = compute_deterministic_priority_key(
        entity_type="IP",
        entity_id="192.168.1.100",
        priority_score=78.50,
        subsystem_scores={"ML": 0.85, "TEMPORAL": 0.60},
        methodology_version="1.0.0",
        provenance_ids=[10, 20, 30],
    )

    # Different order of provenance IDs and subsystem keys
    key2 = compute_deterministic_priority_key(
        entity_type="ip ",
        entity_id=" 192.168.1.100 ",
        priority_score=78.50,
        subsystem_scores={"TEMPORAL": 0.60, "ML": 0.85},
        methodology_version="1.0.0",
        provenance_ids=[30, 10, 20],
    )

    assert key1 == key2
    assert len(key1) == 64


def test_canonical_run_hash_order_independence():
    """Verify that canonical run hash is independent of the order in which entities were processed."""
    params = {"methodology_version": "1.0.0", "weights": {"ML": 0.30}}
    keys1 = ["hash_aaa", "hash_bbb", "hash_ccc"]
    keys2 = ["hash_ccc", "hash_aaa", "hash_bbb"]

    run_hash1 = compute_canonical_run_hash(params, keys1)
    run_hash2 = compute_canonical_run_hash(params, keys2)

    assert run_hash1 == run_hash2
    assert len(run_hash1) == 64
