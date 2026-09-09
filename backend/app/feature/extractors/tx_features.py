"""Transaction entity behavioral feature extractor for Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Exact Satoshi Arithmetic: raw_total_output_satoshis and raw_fee_satoshis are
   exact integers using PostgreSQL BIGINT and Python integer arithmetic.
2. Behavioral Measurements: Features measure transaction structural metrics, fee ratios,
   and telemetry visibility. They NEVER imply guilt or illicit status.
3. Graph Snapshot Semantics: Topology metrics are computed read-only from Phase 5 projection.
4. MULTI_ENTITY Resolution: Participant transactions from Phase 6 coordinated findings
   increment coordination_participant_count individually.
5. Zero Denominators / Null Handling: Zero fee on zero output returns 0.0; fan-out is
   guaranteed input_count >= 1 by Phase 3 DB schema constraints.
"""

from typing import Any
import uuid

import networkx as nx

from app.feature.canonical import compute_deterministic_feature_key
from app.feature.models import BehavioralFeatureRecord


def extract_tx_features(
    txid_str: str,
    feature_run_id: uuid.UUID,
    feature_set_version: str,
    tx_record: dict[str, Any],
    output_records: list[dict[str, Any]],
    network_observations: list[dict[str, Any]],
    graph: nx.MultiDiGraph | None,
    correlations: list[dict[str, Any]],
    temporal_findings: list[dict[str, Any]],
) -> BehavioralFeatureRecord:
    """Extract all approved Transaction behavioral features for a single transaction entity."""
    canonical_txid = txid_str.lower().strip()
    canonical_entity_id = f"tx:{canonical_txid}"

    # 1. Exact Satoshi and Structure Metrics
    total_output_satoshis = int(tx_record.get("total_output_satoshis") or 0)
    fee_satoshis = int(tx_record.get("fee_satoshis") or 0)
    input_count = max(1, int(tx_record.get("input_count") or 1))
    output_count = max(1, int(tx_record.get("output_count") or 1))

    # Fee ratio
    if total_output_satoshis > 0:
        fee_ratio = float(fee_satoshis / total_output_satoshis)
    else:
        fee_ratio = 0.0

    # Fan out ratio
    fan_out_ratio = float(output_count / input_count)

    # Value concentration ratio
    output_amounts = [
        int(out.get("amount_satoshis") or 0) for out in output_records
    ]
    if output_amounts and sum(output_amounts) > 0:
        max_output = max(output_amounts)
        value_concentration_ratio = float(max_output / sum(output_amounts))
    elif total_output_satoshis > 0:
        value_concentration_ratio = 1.0
    else:
        value_concentration_ratio = 1.0

    # 2. Telemetry and Provenance
    supporting_prov_ids: set[int] = set()
    for pid in tx_record.get("provenance_ids", []):
        if pid is not None:
            supporting_prov_ids.add(int(pid))

    supporting_net_obs_ids: set[str] = set()
    for net in network_observations:
        fp = net.get("observation_fingerprint")
        if fp:
            supporting_net_obs_ids.add(str(fp).strip())
        for pid in net.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

    net_obs_count = len(network_observations)

    # 3. Graph Metrics (Read-only from Phase 5 projection)
    graph_degree = 0
    graph_in_degree = 0
    graph_out_degree = 0

    if graph is not None and graph.has_node(canonical_entity_id):
        graph_in_degree = graph.in_degree(canonical_entity_id)
        graph_out_degree = graph.out_degree(canonical_entity_id)
        graph_degree = graph_in_degree + graph_out_degree

        # Retain graph node provenance
        node_data = graph.nodes[canonical_entity_id]
        for pid in node_data.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))

        # Retain graph edge provenance and correlation IDs
        for u, v, k, data in graph.in_edges(canonical_entity_id, keys=True, data=True):
            for pid in data.get("provenance_ids", []):
                if pid is not None:
                    supporting_prov_ids.add(int(pid))
            cid = data.get("correlation_id")
            if cid:
                supporting_corr_ids.add(str(cid).strip())
        for u, v, k, data in graph.out_edges(canonical_entity_id, keys=True, data=True):
            for pid in data.get("provenance_ids", []):
                if pid is not None:
                    supporting_prov_ids.add(int(pid))
            cid = data.get("correlation_id")
            if cid:
                supporting_corr_ids.add(str(cid).strip())

    # 4. Correlations (Phase 4)
    supporting_corr_ids: set[str] = set()
    for c in correlations:
        cid = c.get("correlation_id")
        if cid:
            supporting_corr_ids.add(str(cid).strip())
        for pid in c.get("provenance_ids", []):
            if pid is not None:
                supporting_prov_ids.add(int(pid))
    correlation_count = len(correlations)

    # 5. Temporal Findings (Phase 6)
    value_flow_count = 0
    rapid_dispersal_count = 0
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

        if ftype == "VALUE_VELOCITY_FLOW":
            value_flow_count += 1
        elif ftype == "TEMPORAL_MOTIF":
            motif_type = params.get("motif_type") or tf.get("motif_type")
            if motif_type == "MULTI_OUTPUT_RAPID_DISPERSAL":
                rapid_dispersal_count += 1
        elif ftype == "COORDINATED_ACTIVITY_CANDIDATE":
            participants = params.get("participating_entity_ids", [])
            if canonical_entity_id in participants or canonical_txid in participants:
                coordination_count += 1

    motif_count = rapid_dispersal_count

    # 6. Assemble Feature Values Dictionary
    feature_values: dict[str, Any] = {
        "raw_total_output_satoshis": int(total_output_satoshis),
        "raw_fee_satoshis": int(fee_satoshis),
        "fee_ratio": float(fee_ratio),
        "raw_input_count": int(input_count),
        "raw_output_count": int(output_count),
        "fan_out_ratio": float(fan_out_ratio),
        "value_concentration_ratio": float(value_concentration_ratio),
        "raw_network_observation_count": int(net_obs_count),
        "raw_graph_degree": int(graph_degree),
        "raw_graph_in_degree": int(graph_in_degree),
        "raw_graph_out_degree": int(graph_out_degree),
        "raw_correlation_count": int(correlation_count),
        "raw_temporal_value_flow_count": int(value_flow_count),
        "raw_motif_rapid_dispersal_count": int(rapid_dispersal_count),
        "coordination_participant_count": int(coordination_count),
    }

    # Deterministic Key Computation
    det_key = compute_deterministic_feature_key(
        entity_type="TRANSACTION",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        feature_values=feature_values,
        supporting_transaction_ids=[canonical_txid],
        supporting_network_observation_ids=sorted(supporting_net_obs_ids),
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
    )

    return BehavioralFeatureRecord(
        id=uuid.uuid4(),
        feature_run_id=feature_run_id,
        entity_type="TRANSACTION",
        entity_id=canonical_entity_id,
        feature_set_version=feature_set_version,
        activity_count=1,
        total_satoshis=total_output_satoshis,
        graph_degree=graph_degree,
        temporal_burst_count=0,
        motif_count=motif_count,
        correlation_count=correlation_count,
        feature_values=feature_values,
        supporting_transaction_ids=[canonical_txid],
        supporting_network_observation_ids=sorted(supporting_net_obs_ids),
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=sorted(supporting_corr_ids),
        supporting_temporal_finding_ids=sorted(supporting_temporal_finding_ids),
        supporting_provenance_ids=sorted(supporting_prov_ids),
        deterministic_feature_key=det_key,
    )
