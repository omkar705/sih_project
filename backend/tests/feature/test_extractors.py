"""Tests for IP, Transaction, and Address behavioral feature extractors in Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifications:
- TEST-F12: Graph metric determinism
- TEST-F13: Phase 6 temporal findings consumption
- TEST-F14: Direct evidence provenance
- TEST-F15: Correlation provenance
- TEST-F16: Graph provenance
- TEST-F17: Temporal provenance
- TEST-F27: Graph snapshot sensitivity
- TEST-F29: Raw vs. normalized separation
- TEST-F32: Type-specific provenance tracking
- Isolated graph node handling
- MULTI_ENTITY participant attribution
"""

from datetime import datetime, timezone, timedelta
import uuid
import networkx as nx

from app.feature.extractors.address_features import extract_address_features
from app.feature.extractors.ip_features import extract_ip_features
from app.feature.extractors.tx_features import extract_tx_features
from app.feature.validation import validate_feature_record


def test_ip_feature_extractor_metrics():
    """Verify IP feature extractor calculates observations, intervals, and provenance correctly."""
    now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        {"timestamp": now, "peer_ip": "198.51.100.1", "port": 8333, "txid": "tx1", "observation_fingerprint": "fp1", "provenance_ids": [101]},
        {"timestamp": now + timedelta(seconds=20), "peer_ip": "198.51.100.2", "port": 8333, "txid": "tx1", "observation_fingerprint": "fp2", "provenance_ids": [102]},
        {"timestamp": now + timedelta(seconds=40), "peer_ip": "198.51.100.1", "port": 8333, "txid": None, "observation_fingerprint": "fp3", "provenance_ids": [103]},
    ]

    # Mock in-memory graph
    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1")
    g.add_node("tx:tx1")
    g.add_edge("ip:192.0.2.1", "tx:tx1", key="e1", evidence_class="OBSERVED")

    correlations = [{"correlation_id": "corr-uuid-1", "provenance_ids": [101]}]
    temporal_findings = [
        {"id": "tf-1", "finding_type": "ACTIVITY_BURST", "parameters": {}, "supporting_provenance_ids": [101]},
        {"id": "tf-2", "finding_type": "COORDINATED_ACTIVITY_CANDIDATE", "parameters": {"participating_entity_ids": ["ip:192.0.2.1", "tx:tx1"]}, "supporting_provenance_ids": [102]},
    ]

    run_id = uuid.uuid4()
    rec = extract_ip_features(
        ip_str="192.0.2.1",
        feature_run_id=run_id,
        feature_set_version="1.0.0",
        events=events,
        graph=g,
        correlations=correlations,
        temporal_findings=temporal_findings,
    )

    # 1. Forensic validation
    validate_feature_record(rec)

    # 2. Metric verification
    fv = rec.feature_values
    assert fv["raw_observation_count"] == 3
    assert fv["raw_distinct_peer_ips"] == 2
    assert fv["raw_distinct_ports"] == 1
    assert fv["raw_active_duration_seconds"] == 40.0
    assert fv["inter_event_interval_mean"] == 20.0
    assert abs(fv["inter_event_interval_std"] - 0.0) < 1e-6
    assert fv["raw_associated_tx_count"] == 1
    assert fv["raw_graph_degree"] == 1
    assert fv["graph_observed_edge_ratio"] == 1.0
    assert fv["raw_correlation_count"] == 1
    assert fv["raw_temporal_burst_count"] == 1
    assert fv["coordination_participant_count"] == 1  # MULTI_ENTITY participant resolved

    # 3. Provenance verification (TEST-F14, TEST-F15, TEST-F17, TEST-F32)
    assert rec.supporting_provenance_ids == [101, 102, 103]
    assert rec.supporting_correlation_ids == ["corr-uuid-1"]
    assert "tf-1" in rec.supporting_temporal_finding_ids
    assert "tf-2" in rec.supporting_temporal_finding_ids


def test_tx_feature_extractor_metrics():
    """Verify Transaction feature extractor handles exact Satoshis and fan-out ratios."""
    now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)
    tx_rec = {
        "txid": "abcd" + "0" * 60,
        "block_timestamp": now,
        "fee_satoshis": 15000,
        "total_output_satoshis": 985000,
        "input_count": 2,
        "output_count": 4,
        "provenance_ids": [201],
    }
    outputs = [
        {"output_index": 0, "amount_satoshis": 500000},
        {"output_index": 1, "amount_satoshis": 200000},
        {"output_index": 2, "amount_satoshis": 200000},
        {"output_index": 3, "amount_satoshis": 85000},
    ]
    net_obs = [
        {"observation_fingerprint": "fp_tx_1", "provenance_ids": [202]}
    ]

    rec = extract_tx_features(
        txid_str="abcd" + "0" * 60,
        feature_run_id=uuid.uuid4(),
        feature_set_version="1.0.0",
        tx_record=tx_rec,
        output_records=outputs,
        network_observations=net_obs,
        graph=None,
        correlations=[],
        temporal_findings=[
            {"id": "tf-flow-1", "finding_type": "VALUE_VELOCITY_FLOW", "parameters": {}, "supporting_provenance_ids": [201]}
        ],
    )

    validate_feature_record(rec)
    fv = rec.feature_values

    # Exact Satoshi check
    assert isinstance(fv["raw_total_output_satoshis"], int)
    assert fv["raw_total_output_satoshis"] == 985000
    assert isinstance(fv["raw_fee_satoshis"], int)
    assert fv["raw_fee_satoshis"] == 15000

    # Ratios
    assert fv["fee_ratio"] == 15000 / 985000
    assert fv["fan_out_ratio"] == 4 / 2
    assert fv["value_concentration_ratio"] == 500000 / 985000
    assert fv["raw_temporal_value_flow_count"] == 1
    assert rec.total_satoshis == 985000


def test_address_feature_extractor_metrics():
    """Verify Address feature extractor computes net satoshis, activity duration, intervals."""
    now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)
    addr_rec = {
        "address": "bc1qtestaddress00000000000000000000000000",
        "first_seen": now,
        "last_seen": now + timedelta(seconds=120),
        "tx_count": 2,
    }
    tx_history = [
        {"txid": "tx1", "seen_at": now, "provenance_ids": [301]},
        {"txid": "tx2", "seen_at": now + timedelta(seconds=120), "provenance_ids": [302]},
    ]
    inputs = [{"txid": "tx2", "amount_satoshis": 400000, "provenance_ids": [302]}]
    outputs = [{"txid": "tx1", "amount_satoshis": 1000000, "provenance_ids": [301]}]

    rec = extract_address_features(
        address_str="bc1qtestaddress00000000000000000000000000",
        feature_run_id=uuid.uuid4(),
        feature_set_version="1.0.0",
        address_record=addr_rec,
        tx_history=tx_history,
        input_records=inputs,
        output_records=outputs,
        graph=None,
        correlations=[],
        temporal_findings=[],
    )

    validate_feature_record(rec)
    fv = rec.feature_values

    # Exact Satoshi arithmetic: received (1,000,000) - spent (400,000) = net (600,000)
    assert fv["raw_total_received_satoshis"] == 1000000
    assert fv["raw_total_spent_satoshis"] == 400000
    assert fv["raw_net_value_satoshis"] == 600000
    assert fv["raw_active_duration_seconds"] == 120.0
    assert fv["inter_tx_interval_mean"] == 120.0
    assert fv["inter_tx_interval_std"] is None  # 1 interval -> sample std is None


def test_isolated_graph_node_behavior():
    """Isolated graph nodes receive deterministic zero metrics without error."""
    g = nx.MultiDiGraph()
    # Graph has no node for this IP

    rec = extract_ip_features(
        ip_str="10.0.0.99",
        feature_run_id=uuid.uuid4(),
        feature_set_version="1.0.0",
        events=[{"timestamp": datetime.now(timezone.utc), "provenance_ids": [999]}],
        graph=g,
        correlations=[],
        temporal_findings=[],
    )

    fv = rec.feature_values
    assert fv["raw_graph_degree"] == 0
    assert fv["raw_graph_neighbor_count"] == 0
    assert fv["graph_observed_edge_ratio"] == 0.0


def test_graph_snapshot_sensitivity():
    """TEST-F27: Adding edges to graph snapshot alters graph features."""
    g1 = nx.MultiDiGraph()
    g1.add_node("ip:192.0.2.1")

    g2 = nx.MultiDiGraph()
    g2.add_node("ip:192.0.2.1")
    g2.add_node("tx:tx1")
    g2.add_edge("ip:192.0.2.1", "tx:tx1", key="e1", evidence_class="OBSERVED")

    events = [{"timestamp": datetime.now(timezone.utc), "provenance_ids": [101]}]

    rec1 = extract_ip_features("192.0.2.1", uuid.uuid4(), "1.0.0", events, g1, [], [])
    rec2 = extract_ip_features("192.0.2.1", uuid.uuid4(), "1.0.0", events, g2, [], [])

    assert rec1.feature_values["raw_graph_degree"] == 0
    assert rec2.feature_values["raw_graph_degree"] == 1
    assert rec1.deterministic_feature_key != rec2.deterministic_feature_key


def test_missing_timestamp_behavior():
    """TEST-F11: Events with missing/None timestamps are ignored for interval calculations."""
    now = datetime(2026, 3, 15, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        {"timestamp": now, "provenance_ids": [101]},
        {"timestamp": None, "provenance_ids": [102]},  # Missing timestamp
    ]

    rec = extract_ip_features("192.0.2.1", uuid.uuid4(), "1.0.0", events, None, [], [])
    validate_feature_record(rec)

    # With only 1 valid timestamp, active duration is 0.0 and intervals are None
    assert rec.feature_values["raw_active_duration_seconds"] == 0.0
    assert rec.feature_values["inter_event_interval_mean"] is None
    assert rec.feature_values["inter_event_interval_std"] is None


def test_graph_snapshot_determinism():
    """TEST-F12: Identical graph snapshot yields identical graph metrics across runs."""
    g = nx.MultiDiGraph()
    g.add_node("ip:192.0.2.1")
    g.add_node("tx:tx1")
    g.add_edge("ip:192.0.2.1", "tx:tx1", key="e1", evidence_class="OBSERVED")

    events = [{"timestamp": datetime.now(timezone.utc), "provenance_ids": [101]}]

    rec1 = extract_ip_features("192.0.2.1", uuid.uuid4(), "1.0.0", events, g, [], [])
    rec2 = extract_ip_features("192.0.2.1", uuid.uuid4(), "1.0.0", events, g, [], [])

    assert rec1.feature_values["raw_graph_degree"] == rec2.feature_values["raw_graph_degree"] == 1
    assert rec1.feature_values["graph_observed_edge_ratio"] == rec2.feature_values["graph_observed_edge_ratio"] == 1.0
    assert rec1.deterministic_feature_key == rec2.deterministic_feature_key
