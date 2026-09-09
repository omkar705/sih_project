"""Tests for deterministic finding keys and canonical temporal result hashing.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 2, 9 & 12 Invariants:
- Different evidence -> different deterministic finding key.
- Different window (W=30s vs W=60s) -> different finding key and result hash.
- Different algorithm version -> different result hash.
- Identical inputs -> bitwise-identical result hash.
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.canonical import compute_canonical_temporal_result_hash
from app.temporal.models import EvidenceClass, TemporalFinding, TemporalFindingType
from app.temporal.resolver import compute_deterministic_finding_key


def test_different_evidence_different_finding_key():
    """Verify that different supporting evidence yields different finding keys."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(seconds=10.0)

    key1 = compute_deterministic_finding_key(
        analysis_version="1.0.0",
        finding_type="TRANSACTION_VELOCITY_SPIKE",
        entity_type="TRANSACTION",
        entity_id="tx:1",
        window_start=t0,
        window_end=t1,
        event_count=3,
        elapsed_seconds=10.0,
        value_satoshis=1000,
        supporting_transaction_ids=["tx_a", "tx_b"],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        parameters={"w": 10},
    )

    key2 = compute_deterministic_finding_key(
        analysis_version="1.0.0",
        finding_type="TRANSACTION_VELOCITY_SPIKE",
        entity_type="TRANSACTION",
        entity_id="tx:1",
        window_start=t0,
        window_end=t1,
        event_count=3,
        elapsed_seconds=10.0,
        value_satoshis=1000,
        supporting_transaction_ids=["tx_a", "tx_c"],  # Differing evidence
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        parameters={"w": 10},
    )

    assert key1 != key2


def test_parameter_change_alters_result_hash():
    """Verify that changing an analysis parameter (W=30s vs 60s) alters the canonical result hash."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(seconds=10.0)

    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        finding_type=TemporalFindingType.TRANSACTION_VELOCITY_SPIKE,
        entity_type="TRANSACTION",
        entity_id="tx:test",
        window_start=t0,
        window_end=t1,
        event_count=2,
        elapsed_seconds=10.0,
        value_satoshis=100,
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=["prov1"],
        evidence_class=EvidenceClass.DERIVED,
        explanation="Test finding",
        parameters={"window_seconds": 30.0},
        deterministic_finding_key="a" * 64,
    )

    hash_w30 = compute_canonical_temporal_result_hash(
        algorithm_version="1.0.0",
        analysis_parameters={"window_seconds": 30.0},
        input_scope={},
        findings=[finding],
    )

    hash_w60 = compute_canonical_temporal_result_hash(
        algorithm_version="1.0.0",
        analysis_parameters={"window_seconds": 60.0},
        input_scope={},
        findings=[finding],
    )

    assert hash_w30 != hash_w60


def test_algorithm_version_change_alters_result_hash():
    """Verify that changing algorithm version alters the result hash."""
    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        finding_type=TemporalFindingType.TRANSACTION_VELOCITY_SPIKE,
        entity_type="TRANSACTION",
        entity_id="tx:test",
        window_start=datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc),
        window_end=datetime(2026, 9, 9, 12, 0, 10, tzinfo=timezone.utc),
        event_count=2,
        elapsed_seconds=10.0,
        value_satoshis=100,
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=["prov1"],
        evidence_class=EvidenceClass.DERIVED,
        explanation="Test finding",
        parameters={"p": 1},
        deterministic_finding_key="a" * 64,
    )

    hash_v1 = compute_canonical_temporal_result_hash(
        algorithm_version="1.0.0",
        analysis_parameters={"p": 1},
        input_scope={},
        findings=[finding],
    )

    hash_v2 = compute_canonical_temporal_result_hash(
        algorithm_version="1.1.0",
        analysis_parameters={"p": 1},
        input_scope={},
        findings=[finding],
    )

    assert hash_v1 != hash_v2


def test_deterministic_rebuild_bitwise_identical_hash():
    """Verify that rebuilding from identical state yields bitwise-identical hash."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(seconds=10.0)

    f1 = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        finding_type=TemporalFindingType.TRANSACTION_VELOCITY_SPIKE,
        entity_type="TRANSACTION",
        entity_id="tx:test",
        window_start=t0,
        window_end=t1,
        event_count=2,
        elapsed_seconds=10.0,
        value_satoshis=100,
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=["prov1"],
        evidence_class=EvidenceClass.DERIVED,
        explanation="Test finding",
        parameters={"p": 1},
        deterministic_finding_key="b" * 64,
    )

    hash1 = compute_canonical_temporal_result_hash("1.0.0", {"p": 1}, {}, [f1])
    hash2 = compute_canonical_temporal_result_hash("1.0.0", {"p": 1}, {}, [f1])

    assert hash1 == hash2
    assert len(hash1) == 64
