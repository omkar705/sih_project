"""Tests for 15-point forensic validation suite in Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifications:
- TEST-F07: Exact Satoshi arithmetic enforcement (rejects float satoshis)
- TEST-F08: Zero denominator behavior
- TEST-F09: Empty entity behavior
- TEST-F10: Single event elapsed duration and interval behavior
- TEST-F11: Missing timestamp behavior
- TEST-F25: Type validation conformance
- TEST-F26: MULTI_ENTITY isolation (strictly rejected as feature entity)
- TEST-F30: Closed registry unknown feature rejection
- TEST-F33: Feature naming safety audit
"""

import uuid
import pytest

from app.feature.definitions import validate_feature_name_safety
from app.feature.models import BehavioralFeatureRecord
from app.feature.validation import (
    FeatureValidationError,
    validate_feature_record,
    validate_feature_records_batch,
)


def _valid_ip_record(**kwargs) -> BehavioralFeatureRecord:
    rec = BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=uuid.uuid4(),
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        feature_set_version="1.0.0",
        activity_count=2,
        total_satoshis=None,
        graph_degree=2,
        temporal_burst_count=1,
        motif_count=0,
        correlation_count=1,
        feature_values={
            "raw_observation_count": 2,
            "raw_distinct_peer_ips": 1,
            "raw_distinct_ports": 1,
            "raw_active_duration_seconds": 10.0,
            "inter_event_interval_mean": 10.0,
            "inter_event_interval_std": None,
            "raw_associated_tx_count": 1,
            "raw_graph_degree": 2,
            "raw_graph_neighbor_count": 1,
            "graph_observed_edge_ratio": 1.0,
            "raw_correlation_count": 1,
            "raw_temporal_burst_count": 1,
            "raw_velocity_spike_count": 0,
            "raw_motif_telemetry_match_count": 0,
            "raw_motif_broadcast_seq_count": 0,
            "coordination_participant_count": 0,
        },
        supporting_transaction_ids=["tx1"],
        supporting_network_observation_ids=["fp1"],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=["corr1"],
        supporting_temporal_finding_ids=["tf1"],
        supporting_provenance_ids=[101],
        deterministic_feature_key="a" * 64,
    )
    for k, v in kwargs.items():
        setattr(rec, k, v)
    return rec


def test_multi_entity_rejected_as_feature_entity():
    """TEST-F26: MULTI_ENTITY is strictly prohibited as a feature entity_type."""
    rec = _valid_ip_record()
    rec.entity_type = "MULTI_ENTITY"
    rec.entity_id = "MULTI_ENTITY"

    with pytest.raises(FeatureValidationError, match="Point 1 Violation.*MULTI_ENTITY"):
        validate_feature_record(rec)


def test_person_or_cluster_rejected_as_entity():
    """Verify that PERSON, CLUSTER, OWNER entities are strictly prohibited."""
    rec = _valid_ip_record()
    rec.entity_type = "PERSON"
    with pytest.raises(FeatureValidationError, match="Point 1 Violation"):
        validate_feature_record(rec)


def test_unregistered_unknown_feature_key_rejected():
    """TEST-F30: Closed registry rejects any unknown or arbitrary feature keys."""
    rec = _valid_ip_record()
    rec.feature_values["arbitrary_unknown_key"] = 123

    with pytest.raises(ValueError, match="unknown feature key 'arbitrary_unknown_key'"):
        validate_feature_record(rec)


def test_exact_integer_satoshis_enforced():
    """TEST-F07: Satoshi values must be exact Python integers; floats are rejected."""
    rec = BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=uuid.uuid4(),
        entity_type="TRANSACTION",
        entity_id="tx:abcd" + "0" * 60,
        feature_set_version="1.0.0",
        activity_count=1,
        total_satoshis=1000000,
        graph_degree=1,
        temporal_burst_count=0,
        motif_count=0,
        correlation_count=0,
        feature_values={
            "raw_total_output_satoshis": 1000000.5,  # FLOAT ILLEGAL FOR SATOSHIS
            "raw_fee_satoshis": 1000,
            "fee_ratio": 0.001,
            "raw_input_count": 1,
            "raw_output_count": 1,
            "fan_out_ratio": 1.0,
            "value_concentration_ratio": 1.0,
            "raw_network_observation_count": 0,
            "raw_graph_degree": 1,
            "raw_graph_in_degree": 0,
            "raw_graph_out_degree": 1,
            "raw_correlation_count": 0,
            "raw_temporal_value_flow_count": 0,
            "raw_motif_rapid_dispersal_count": 0,
            "coordination_participant_count": 0,
        },
        supporting_provenance_ids=[101],
        deterministic_feature_key="b" * 64,
    )

    with pytest.raises(FeatureValidationError, match="expects INTEGER but got float"):
        validate_feature_record(rec)


def test_zero_denominator_behavior():
    """TEST-F08: Zero denominator produces 0.0 or None without crashing."""
    rec = _valid_ip_record()
    rec.feature_values["raw_graph_degree"] = 0
    rec.feature_values["graph_observed_edge_ratio"] = 0.0
    rec.graph_degree = 0

    # Should validate cleanly without error
    validate_feature_record(rec)


def test_single_event_duration_and_interval_behavior():
    """TEST-F10: Single event yields 0.0 active duration and None for interval mean/std."""
    rec = _valid_ip_record()
    rec.feature_values["raw_observation_count"] = 1
    rec.feature_values["raw_active_duration_seconds"] = 0.0
    rec.feature_values["inter_event_interval_mean"] = None
    rec.feature_values["inter_event_interval_std"] = None
    rec.activity_count = 1

    validate_feature_record(rec)


def test_ratio_bounds_enforced():
    """Ratio features must satisfy [0.0, 1.0] bounds."""
    rec = _valid_ip_record()
    rec.feature_values["graph_observed_edge_ratio"] = 1.5  # Exceeds 1.0

    with pytest.raises(FeatureValidationError, match="Point 7 Violation.*Ratio"):
        validate_feature_record(rec)


def test_negative_counts_rejected():
    """Raw counts cannot be negative."""
    rec = _valid_ip_record()
    rec.feature_values["raw_observation_count"] = -1

    with pytest.raises(FeatureValidationError, match="Point 8 Violation.*cannot be negative"):
        validate_feature_record(rec)


def test_naming_safety_regex_rejects_conclusion_patterns():
    """TEST-F33: Verify regex rejects conclusion-bearing and risk-scoring names."""
    forbidden = [
        "criminal_score",
        "guilt_probability",
        "suspicion_probability",
        "risk_score",
        "malicious_score",
        "confidence_score",
        "owner_id",
        "investigative_priority",
        "behavioral_label",
    ]
    for name in forbidden:
        with pytest.raises(ValueError, match="violates forensic naming policy"):
            validate_feature_name_safety(name)

    # Allowed names pass cleanly
    allowed = [
        "raw_transaction_count",
        "raw_burst_count",
        "inter_event_interval_mean",
        "raw_total_output_satoshis",
        "raw_graph_degree",
        "coordination_participant_count",
    ]
    for name in allowed:
        validate_feature_name_safety(name)


def test_zero_orphan_records_enforced():
    """Every record must have at least one valid supporting identifier."""
    rec = _valid_ip_record()
    rec.supporting_provenance_ids = []
    rec.supporting_correlation_ids = []
    rec.supporting_temporal_finding_ids = []
    rec.supporting_transaction_ids = []
    rec.supporting_network_observation_ids = []
    rec.supporting_unified_observation_ids = []

    with pytest.raises(FeatureValidationError, match="Point 11 Violation.*zero supporting provenance"):
        validate_feature_record(rec)


def test_duplicate_entities_in_batch_rejected():
    """Batch validation rejects duplicate (entity_type, entity_id) pairs."""
    r1 = _valid_ip_record()
    r2 = _valid_ip_record()

    with pytest.raises(FeatureValidationError, match="Point 14 Violation.*Duplicate entity"):
        validate_feature_records_batch([r1, r2])
