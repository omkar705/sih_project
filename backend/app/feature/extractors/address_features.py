"""Address entity behavioral feature extractor for Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Exact Satoshi Arithmetic: raw_total_received_satoshis, raw_total_spent_satoshis,
   and raw_net_value_satoshis are exact integers using PostgreSQL BIGINT and Python
   integer arithmetic.
2. Behavioral Measurements: Features measure transaction activity frequency, value flows,
   and graph connectivity. They NEVER imply wallet clustering or owner identity.
3. Graph Snapshot Semantics: Topology metrics are computed read-only from Phase 5 projection.
4. MULTI_ENTITY Resolution: Participant addresses from Phase 6 coordinated findings
   increment coordination_participant_count individually.
5. Zero Denominators / Null Handling: Interval statistics return None when tx_count < 2.
"""

from datetime import datetime
import math
from typing import Any
import uuid

import networkx as nx

from app.feature.canonical import compute_deterministic_feature_key
from app.feature.models import BehavioralFeatureRecord


def extract_address_features(
    address_str: str,
    feature_run_id: uuid.UUID,
    feature_set_version: str,
    address_record: dict[str, Any],
    tx_history: list[dict[str, Any]],
    input_records: list[dict[str, Any]],
    output_records: list[dict[str, Any]],
    graph: nx.MultiDiGraph | None,
    correlations: list[dict[str, Any]],
    temporal_findings: list[dict[str, Any]],
) -> BehavioralFeatureRecord:
    """Extract all approved Address behavioral features for a single address entity."""
    canonical_addr = address_str.strip()
    canonical_entity_id = f"address:{canonical_addr}"

    # 1. Exact Satoshi Calculations
    total_received_satoshis = sum(
        int(out.get("amount_satoshis") or 0) for out in output_records
    )
    total_spent_satoshis = sum(
        int(inp.get("amount_satoshis") or 0) for inp in input_records
    )
    net_value_satoshis = total_received_satoshis - total_spent_satoshis

    tx_count = int(address_record.get("tx_count") or len(tx_history) or 1)

    # 2. Activity Span and Inter-Transaction Intervals
    first_seen: datetime | None = address_record.get("first_seen")
    last_seen: datetime | None = address_record.get("last_seen")

    active_duration_seconds = 0.0
    if first_seen and last_seen:
        active_duration_seconds = max(0.0, (last_seen - first_seen).total_seconds())

    tx_timestamps: list[datetime] = []
    associated_txids: set[str] = set()
    for tx in tx_history:
        ts = tx.get("seen_at")
        if ts:
            tx_timestamps.append(ts)
        t_id = tx.get("txid")
        if t_id:
            associated_txids.add(str(t_id).lower().strip())

    interval_mean: float | None = None
    interval_std: float | None = None

    if len(tx_timestamps) >= 2:
        sorted_tx_ts = sorted(tx_timestamps)
        intervals = [
            (sorted_tx_ts[i] - sorted_tx_ts[i - 1]).total_seconds()
            for i in range(1, len(sorted_tx_ts))
        ]
        interval_mean = float(sum(intervals) / len(intervals))
        if len(intervals) >= 2:
            var = sum((x - interval_mean) ** 2 for x in intervals) / (len(intervals) - 1)
            interval_std = float(math.sqrt(var))
        else:
            interval_std = None

    # 3. Provenance Collection
    supporting_prov_ids: set[int] = set()
    for rec in input_records + output_records + tx_history:
        for pid in rec.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

    # 4. Graph Metrics (Read-only from Phase 5 projection)
    graph_degree = 0
    graph_in_degree = 0
    graph_out_degree = 0
    neighbor_count = 0
    derived_edge_count = 0

    if graph is not None and graph.has_node(canonical_entity_id):
        graph_in_degree = graph.in_degree(canonical_entity_id)
        graph_out_degree = graph.out_degree(canonical_entity_id)
        graph_degree = graph_in_degree + graph_out_degree

        neighbors = set(graph.predecessors(canonical_entity_id)) | set(graph.successors(canonical_entity_id))
        neighbor_count = len(neighbors)

        # Retain graph node provenance
        node_data = graph.nodes[canonical_entity_id]
        for pid in node_data.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

        # Count derived edges and retain edge provenance & correlation IDs
        for u, v, k, data in graph.in_edges(canonical_entity_id, keys=True, data=True):
            if data.get("evidence_class") == "DERIVED":
                derived_edge_count += 1
            for pid in data.get("provenance_ids", []):
                if pid is not None:
                    supporting_prov_ids.add(int(pid))
            cid = data.get("correlation_id")
            if cid:
                supporting_corr_ids.add(str(cid).strip())

        for u, v, k, data in graph.out_edges(canonical_entity_id, keys=True, data=True):
            if data.get("evidence_class") == "DERIVED":
                derived_edge_count += 1
            for pid in data.get("provenance_ids", []):
                if pid is not None:
                    supporting_prov_ids.add(int(pid))
            cid = data.get("correlation_id")
            if cid:
                supporting_corr_ids.add(str(cid).strip())

    # 5. Correlations (Phase 4)
    supporting_corr_ids: set[str] = set()
    for c in correlations:
        cid = c.get("correlation_id")
        if cid:
            supporting_corr_ids.add(str(cid).strip())
        for pid in c.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))
    correlation_count = len(correlations)

    # 6. Temporal Findings (Phase 6)
    burst_count = 0
    recurrent_burst_count = 0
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
        elif ftype == "TEMPORAL_MOTIF":
            motif_type = params.get("motif_type") or tf.get("motif_type")
            if motif_type == "ADDRESS_RECURRENT_ACTIVITY_BURST":
                recurrent_burst_count += 1
        elif ftype == "COORDINATED_ACTIVITY_CANDIDATE":
            participants = params.get("participating_entity_ids", [])
            if canonical_entity_id in participants or canonical_addr in participants:
                coordination_count += 1

    motif_count = recurrent_burst_count

    # 7. Assemble Feature Values Dictionary
    feature_values: dict[str, Any] = {
        "raw_address_tx_count": int(tx_count),
        "raw_total_received_satoshis": int(total_received_satoshis),
        "raw_total_spent_satoshis": int(total_spent_satoshis),
        "raw_net_value_satoshis": int(net_value_satoshis),
        "raw_active_duration_seconds": float(active_duration_seconds),
        "inter_tx_interval_mean": interval_mean,
        "inter_tx_interval_std": interval_std,
        "raw_graph_degree": int(graph_degree),
        "raw_graph_in_degree": int(graph_in_degree),
        "raw_graph_out_degree": int(graph_out_degree),
        "raw_graph_neighbor_count": int(neighbor_count),
        "raw_derived_edge_count": int(derived_edge_count),
        "raw_correlation_count": int(correlation_count),
        "raw_temporal_burst_count": int(burst_count),
        "raw_motif_recurrent_burst_count": int(recurrent_burst_count),
        "coordination_participant_count": int(coordination_count),
    }

    # Deterministic Key Computation
    det_key = compute_deterministic_feature_key(
        entity_type="ADDRESS",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        feature_values=feature_values,
        supporting_transaction_ids=sorted(associated_txids),
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[canonical_addr],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
    )

    return BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=feature_run_id,
        entity_type="ADDRESS",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        activity_count=tx_count,
        total_satoshis=total_received_satoshis,
        graph_degree=graph_degree,
        temporal_burst_count=burst_count,
        motif_count=motif_count,
        correlation_count=correlation_count,
        feature_values=feature_values,
        supporting_transaction_ids=sorted(associated_txids),
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[canonical_addr],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
        deterministic_feature_key=det_key,
    )
