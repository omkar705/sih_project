"""Tests for Phase 9 signal extraction across analytical subsystems."""

from datetime import datetime, timezone
import uuid
import pytest

from app.db.models.correlation import EvidenceCorrelationModel
from app.db.models.feature import BehavioralFeatureRecordModel
from app.db.models.ml import MLAnomalyResultModel, MLExplanationModel
from app.db.models.temporal import TemporalFindingModel
from app.intelligence.models import EvidenceClass, PriorityConfiguration, SignalSource
from app.intelligence.signals import (
    extract_behavioral_signals,
    extract_correlation_signals,
    extract_graph_signals,
    extract_ml_signals,
    extract_temporal_signals,
)


def test_extract_ml_signals():
    """Verify ML anomaly signal extraction and secondary feature deviation extraction."""
    cfg = PriorityConfiguration()
    res_id = uuid.uuid4()
    inf_id = uuid.uuid4()
    feat_id = uuid.uuid4()

    ml_res = MLAnomalyResultModel(
        id=res_id,
        inference_run_id=inf_id,
        feature_record_id=feat_id,
        entity_type="IP",
        entity_id="10.0.0.1",
        raw_anomaly_score=-0.25,
        normalized_anomaly_score=82.5,
        anomaly_rank=1,
        is_anomaly=True,
        threshold_used=70.0,
        model_version="1.0.0",
        feature_set_version="1.0.0",
        supporting_provenance_ids=[10, 20],
        deterministic_result_key="mock_ml_key",
    )

    ml_expl = MLExplanationModel(
        id=uuid.uuid4(),
        anomaly_result_id=res_id,
        entity_type="IP",
        entity_id="10.0.0.1",
        top_contributing_features=[
            {
                "feature_name": "raw_temporal_burst_count",
                "contribution_score": 0.45,
                "robust_z_score": 6.5,
                "empirical_value": 15,
            }
        ],
        explanation_text="Anomalous burst rate",
    )

    signals = extract_ml_signals([ml_res], {res_id: ml_expl}, cfg)

    assert len(signals) == 2
    # Primary outlier signal
    sig1 = signals[0]
    assert sig1.source_subsystem == SignalSource.ML
    assert sig1.signal_type == "ML_ANOMALY_OUTLIER"
    assert sig1.raw_value == 82.5
    assert sig1.raw_unit == "anomaly_score_pct"
    assert sig1.normalized_intensity == 0.825
    assert sig1.evidence_class == EvidenceClass.INFERRED
    assert sig1.supporting_provenance_ids == [10, 20]

    # Secondary driver signal
    sig2 = signals[1]
    assert sig2.source_subsystem == SignalSource.ML
    assert sig2.signal_type == "ML_HIGH_FEATURE_DEVIATION"
    assert sig2.raw_value == 6.5
    assert sig2.normalized_intensity == 0.65
    assert sig2.evidence_class == EvidenceClass.INFERRED


def test_extract_temporal_signals():
    """Verify temporal findings signal extraction with bursts, velocity, and coordinated events."""
    cfg = PriorityConfiguration()
    run_id = uuid.uuid4()

    f1 = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=run_id,
        finding_type="BURST_WINDOW",
        entity_type="IP",
        entity_id="10.0.0.2",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        event_count=10,
        elapsed_seconds=30.0,
        value_satoshis=0,
        supporting_provenance_ids=[30, 40],
        evidence_class="DERIVED",
        explanation="10 events in 30s",
        parameters={},
        deterministic_finding_key="mock_key_f1",
    )

    f2 = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=run_id,
        finding_type="HIGH_VELOCITY",
        entity_type="ADDRESS",
        entity_id="1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        event_count=5,
        elapsed_seconds=10.0,
        value_satoshis=100000000,  # 1 BTC in 10s = 10^7 sat/s
        supporting_provenance_ids=[50],
        evidence_class="DERIVED",
        explanation="Rapid transfer",
        parameters={},
        deterministic_finding_key="mock_key_f2",
    )

    signals = extract_temporal_signals([f1, f2], cfg)
    assert len(signals) == 2

    assert signals[0].signal_type == "TEMPORAL_BURST_EVENT"
    assert signals[0].raw_value == 10.0
    assert signals[0].normalized_intensity == 0.5  # 10 / 20 ceiling

    assert signals[1].signal_type == "RAPID_VALUE_VELOCITY"
    assert signals[1].raw_value == 10000000.0
    assert 0.0 < signals[1].normalized_intensity <= 1.0


def test_extract_correlation_signals():
    """Verify correlation signals extracted for both source and target entity."""
    cfg = PriorityConfiguration()
    corr = EvidenceCorrelationModel(
        id=1,
        correlation_type="TEMPORAL_PROXIMITY_IP_TX",
        evidence_class="DERIVED",
        source_entity_type="IP",
        source_entity_id="192.168.1.50",
        target_entity_type="TRANSACTION",
        target_entity_id="tx_test_12345",
        relationship_semantics="IP broadcast tx within 1.5s",
        correlation_key="mock_corr_key",
        correlation_run_id=uuid.uuid4(),
    )

    signals = extract_correlation_signals([corr], {1: [77, 88]}, cfg)
    assert len(signals) == 2
    # One for IP, one for TRANSACTION
    entities = {(s.entity_type, s.entity_id) for s in signals}
    assert ("IP", "192.168.1.50") in entities
    assert ("TRANSACTION", "tx_test_12345") in entities
    assert signals[0].supporting_provenance_ids == [77, 88]


def test_extract_graph_and_behavioral_signals():
    """Verify graph and behavioral feature signal extraction."""
    cfg = PriorityConfiguration()
    graph_entities = [
        {
            "entity_type": "ADDRESS",
            "entity_id": "addr_high_deg",
            "degree": 25.0,
            "supporting_provenance_ids": [99],
        }
    ]
    graph_signals = extract_graph_signals(graph_entities, cfg)
    assert len(graph_signals) == 1
    assert graph_signals[0].signal_type == "HIGH_DEGREE_CONNECTIVITY"
    assert 0.0 < graph_signals[0].normalized_intensity <= 1.0

    feat = BehavioralFeatureRecordModel(
        id=uuid.uuid4(),
        feature_run_id=uuid.uuid4(),
        entity_type="IP",
        entity_id="10.0.0.99",
        feature_set_version="1.0.0",
        activity_count=15,
        total_satoshis=0,
        graph_degree=4,
        temporal_burst_count=8,
        motif_count=0,
        correlation_count=3,
        feature_values={},
        supporting_provenance_ids=[101, 102],
        deterministic_feature_key="mock_feat_key",
    )
    beh_signals = extract_behavioral_signals([feat], cfg)
    assert len(beh_signals) >= 2
    types = {s.signal_type for s in beh_signals}
    assert "EXTREME_BEHAVIORAL_METRIC" in types
    assert "HIGH_ACTIVITY_VOLUME" in types
