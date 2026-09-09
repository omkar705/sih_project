"""IP entity behavioral feature extractor for Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Behavioral Measurements: Features measure empirical telemetry facts and derived
   analytical metrics. They NEVER imply identity, criminal attribution, or ownership.
2. Exact Satoshi/Count Values: All counts are integers; elapsed times are floats in seconds.
3. Graph Snapshot Semantics: Topology metrics are computed read-only from Phase 5 projection.
4. MULTI_ENTITY Resolution: Participant IPs from Phase 6 coordinated findings increment
   coordination_participant_count individually.
5. Zero Denominators / Null Handling: Empty intervals return None; isolated nodes return 0.0.
"""

from datetime import datetime
import math
from typing import Any
import uuid

import networkx as nx

from app.feature.canonical import compute_deterministic_feature_key
from app.feature.models import BehavioralFeatureRecord


def extract_ip_features(
    ip_str: str,
    feature_run_id: uuid.UUID,
    feature_set_version: str,
    events: list[dict[str, Any]],
    graph: nx.MultiDiGraph | None,
    correlations: list[dict[str, Any]],
    temporal_findings: list[dict[str, Any]],
) -> BehavioralFeatureRecord:
    """Extract all approved IP behavioral features for a single IP entity."""
    canonical_entity_id = f"ip:{ip_str.strip()}"

    # 1. Telemetry Observations
    obs_count = len(events)
    peer_ips: set[str] = set()
    ports: set[int] = set()
    associated_txids: set[str] = set()
    timestamps: list[datetime] = []
    supporting_prov_ids: set[int] = set()
    supporting_net_obs_ids: set[str] = set()
    supporting_uni_obs_ids: set[str] = set()

    for ev in events:
        ts = ev.get("timestamp")
        if ts:
            timestamps.append(ts)
        peer = ev.get("peer_ip")
        if peer and peer != ip_str:
            peer_ips.add(str(peer))
        port = ev.get("port")
        if port is not None:
            ports.add(int(port))
        txid = ev.get("txid")
        if txid:
            associated_txids.add(str(txid).lower().strip())
        for pid in ev.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))
        if ev.get("observation_fingerprint"):
            supporting_net_obs_ids.add(str(ev["observation_fingerprint"]).strip())
        if ev.get("observation_id"):
            supporting_uni_obs_ids.add(str(ev["observation_id"]).strip())

    # Temporal duration and intervals
    active_duration_seconds = 0.0
    interval_mean: float | None = None
    interval_std: float | None = None

    if timestamps:
        sorted_ts = sorted(timestamps)
        active_duration_seconds = max(0.0, (sorted_ts[-1] - sorted_ts[0]).total_seconds())

        if len(sorted_ts) >= 2:
            intervals = [
                (sorted_ts[i] - sorted_ts[i - 1]).total_seconds()
                for i in range(1, len(sorted_ts))
            ]
            interval_mean = float(sum(intervals) / len(intervals))
            if len(intervals) >= 2:
                var = sum((x - interval_mean) ** 2 for x in intervals) / (len(intervals) - 1)
                interval_std = float(math.sqrt(var))
            else:
                interval_std = None

    # 2. Graph Metrics (Read-only from Phase 5 projection)
    graph_degree = 0
    neighbor_count = 0
    observed_edge_ratio = 0.0

    if graph is not None and graph.has_node(canonical_entity_id):
        in_deg = graph.in_degree(canonical_entity_id)
        out_deg = graph.out_degree(canonical_entity_id)
        graph_degree = in_deg + out_deg

        neighbors = set(graph.predecessors(canonical_entity_id)) | set(graph.successors(canonical_entity_id))
        neighbor_count = len(neighbors)

        # Retain graph node provenance
        node_data = graph.nodes[canonical_entity_id]
        for pid in node_data.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

        if graph_degree > 0:
            observed_edges = 0
            # Incident in-edges
            for u, v, k, data in graph.in_edges(canonical_entity_id, keys=True, data=True):
                if data.get("evidence_class") == "OBSERVED":
                    observed_edges += 1
                for pid in data.get("provenance_ids", []):
                    if pid is not None:
                        supporting_prov_ids.add(int(pid))
                cid = data.get("correlation_id")
                if cid:
                    supporting_corr_ids.add(str(cid).strip())
            # Incident out-edges
            for u, v, k, data in graph.out_edges(canonical_entity_id, keys=True, data=True):
                if data.get("evidence_class") == "OBSERVED":
                    observed_edges += 1
                for pid in data.get("provenance_ids", []):
                    if pid is not None:
                        supporting_prov_ids.add(int(pid))
                cid = data.get("correlation_id")
                if cid:
                    supporting_corr_ids.add(str(cid).strip())
            observed_edge_ratio = float(observed_edges / graph_degree)

    # 3. Correlations (Phase 4)
    supporting_corr_ids: set[str] = set()
    for c in correlations:
        cid = c.get("correlation_id")
        if cid:
            supporting_corr_ids.add(str(cid).strip())
        for pid in c.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))
    correlation_count = len(correlations)

    # 4. Temporal Findings (Phase 6)
    burst_count = 0
    velocity_spike_count = 0
    motif_telemetry_count = 0
    motif_broadcast_count = 0
    coordination_count = 0
    supporting_temporal_finding_ids: set[str] = set()

    for tf in temporal_findings:
        fid = tf.get("id") or tf.get("deterministic_finding_key")
        if fid:
            supporting_temporal_finding_ids.add(str(fid).strip())
        for pid in tf.get("supporting_provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

        ftype = str(tf.get("finding_type", ""))
        params = tf.get("parameters", {}) or {}

        if ftype == "ACTIVITY_BURST":
            burst_count += 1
        elif ftype == "TRANSACTION_VELOCITY_SPIKE":
            velocity_spike_count += 1
        elif ftype == "TEMPORAL_MOTIF":
            motif_type = params.get("motif_type") or tf.get("motif_type")
            if motif_type == "SYNCHRONOUS_TELEMETRY_MATCH":
                motif_telemetry_count += 1
            elif motif_type == "REPEATED_IP_BROADCAST_SEQUENCE":
                motif_broadcast_count += 1
        elif ftype == "COORDINATED_ACTIVITY_CANDIDATE":
            participants = params.get("participating_entity_ids", [])
            if canonical_entity_id in participants or ip_str in participants:
                coordination_count += 1

    motif_count = motif_telemetry_count + motif_broadcast_count

    # 5. Assemble Feature Values Dictionary
    feature_values: dict[str, Any] = {
        "raw_observation_count": int(obs_count),
        "raw_distinct_peer_ips": int(len(peer_ips)),
        "raw_distinct_ports": int(len(ports)),
        "raw_active_duration_seconds": float(active_duration_seconds),
        "inter_event_interval_mean": interval_mean,
        "inter_event_interval_std": interval_std,
        "raw_associated_tx_count": int(len(associated_txids)),
        "raw_graph_degree": int(graph_degree),
        "raw_graph_neighbor_count": int(neighbor_count),
        "graph_observed_edge_ratio": float(observed_edge_ratio),
        "raw_correlation_count": int(correlation_count),
        "raw_temporal_burst_count": int(burst_count),
        "raw_velocity_spike_count": int(velocity_spike_count),
        "raw_motif_telemetry_match_count": int(motif_telemetry_count),
        "raw_motif_broadcast_seq_count": int(motif_broadcast_count),
        "coordination_participant_count": int(coordination_count),
    }

    # Deterministic Key Computation
    det_key = compute_deterministic_feature_key(
        entity_type="IP",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        feature_values=feature_values,
        supporting_transaction_ids=sorted(associated_txids),
        supporting_network_observation_ids=sorted(supporting_net_obs_ids),
        supporting_unified_observation_ids=sorted(supporting_uni_obs_ids),
        supporting_address_ids=[],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
    )

    return BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=feature_run_id,
        entity_type="IP",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        activity_count=obs_count,
        total_satoshis=None,
        graph_degree=graph_degree,
        temporal_burst_count=burst_count,
        motif_count=motif_count,
        correlation_count=correlation_count,
        feature_values=feature_values,
        supporting_transaction_ids=sorted(associated_txids),
        supporting_network_observation_ids=sorted(supporting_net_obs_ids),
        supporting_unified_observation_ids=sorted(supporting_uni_obs_ids),
        supporting_address_ids=[],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
        deterministic_feature_key=det_key,
    )
