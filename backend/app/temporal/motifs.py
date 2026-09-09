"""Schema-grounded temporal motifs engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Grounded strictly in existing Phase 3/4 schema relationships.
   - Phase 3 transaction_inputs does NOT persist prevout_hash.
   - Therefore, direct TX1 -> TX2 spend chains (RAPID_RELAY_TO_SPEND) are PROHIBITED
     and strictly excluded.
2. Approved Schema-Grounded Motifs:
   - SYNCHRONOUS_TELEMETRY_MATCH
   - MULTI_OUTPUT_RAPID_DISPERSAL
   - REPEATED_IP_BROADCAST_SEQUENCE
   - ADDRESS_RECURRENT_ACTIVITY_BURST
3. Observed vs Derived:
   - Motifs are DERIVED analytical measurements.
"""

from collections import defaultdict
from datetime import datetime
import uuid

from app.temporal.models import (
    EvidenceClass,
    TemporalEvent,
    TemporalFinding,
    TemporalFindingType,
    TemporalMotifType,
)
from app.temporal.resolver import compute_deterministic_finding_key

DISALLOWED_MOTIFS = {"RAPID_RELAY_TO_SPEND", "TRANSACTION_SPEND_CHAIN"}


def detect_schema_grounded_motifs(
    events: list[TemporalEvent],
    correlation_records: list[dict],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    window_seconds: float = 30.0,
) -> list[TemporalFinding]:
    """Detect approved schema-grounded temporal motifs.

    Direct transaction spend-chains are rejected and never generated.
    """
    if not events:
        return []

    findings: list[TemporalFinding] = []

    # 1. SYNCHRONOUS_TELEMETRY_MATCH
    # Backed by Phase 4 NETWORK_UNIFIED_MATCH correlations
    net_uni_corrs = [c for c in correlation_records if c.get("correlation_type") == "NETWORK_UNIFIED_MATCH"]
    for corr in net_uni_corrs:
        corr_id = str(corr["correlation_id"])
        src = corr["source_entity_id"]
        tgt = corr["target_entity_id"]
        corr_prov = [str(p) for p in corr.get("provenance_ids", [])]

        matching_events = [e for e in events if e.entity_id in (src, tgt)]
        if len(matching_events) >= 2:
            sorted_e = sorted(matching_events, key=lambda x: x.timestamp)
            diff = (sorted_e[-1].timestamp - sorted_e[0].timestamp).total_seconds()
            if diff <= float(window_seconds):
                w_start = sorted_e[0].timestamp
                w_end = sorted_e[-1].timestamp
                elapsed = diff

                tx_ids = sorted(set(e.txid for e in sorted_e if e.txid))
                net_ids = sorted(set(e.observation_fingerprint for e in sorted_e if e.observation_fingerprint))
                uni_ids = sorted(set(e.observation_id for e in sorted_e if e.observation_id))
                all_prov = sorted(set(p for e in sorted_e for p in e.provenance_ids).union(corr_prov))

                params = {
                    "motif_type": TemporalMotifType.SYNCHRONOUS_TELEMETRY_MATCH.value,
                    "window_seconds": float(window_seconds),
                    "correlation_id": corr_id,
                    "participating_entity_ids": sorted([src, tgt]),
                }

                finding_key = compute_deterministic_finding_key(
                    analysis_version=analysis_version,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF.value,
                    entity_type="MULTI_ENTITY",
                    entity_id="MULTI_ENTITY",
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=None,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=net_ids,
                    supporting_unified_observation_ids=uni_ids,
                    supporting_correlation_ids=[corr_id],
                    parameters=params,
                )

                explanation = (
                    f"Temporal motif [SYNCHRONOUS_TELEMETRY_MATCH]: Telemetry co-observations {src} and {tgt} "
                    f"matched within {elapsed:.6f}s (window: {window_seconds:.1f}s) backed by correlation {corr_id}."
                )

                finding = TemporalFinding(
                    id=uuid.uuid4(),
                    analysis_run_id=analysis_run_id,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF,
                    entity_type="MULTI_ENTITY",
                    entity_id="MULTI_ENTITY",
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=None,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=net_ids,
                    supporting_unified_observation_ids=uni_ids,
                    supporting_correlation_ids=[corr_id],
                    supporting_provenance_ids=all_prov,
                    evidence_class=EvidenceClass.DERIVED,
                    explanation=explanation,
                    parameters=params,
                    deterministic_finding_key=finding_key,
                )
                findings.append(finding)

    # 2. REPEATED_IP_BROADCAST_SEQUENCE
    # An IP associated with multiple distinct confirmed transactions within window W
    ip_events = defaultdict(list)
    for e in events:
        if e.entity_type == "IP" and e.txid:
            ip_events[e.entity_id].append(e)

    for ip_eid, ev_list in ip_events.items():
        distinct_txids = sorted(set(e.txid for e in ev_list if e.txid))
        if len(distinct_txids) >= 2:
            sorted_e = sorted(ev_list, key=lambda x: x.timestamp)
            diff = (sorted_e[-1].timestamp - sorted_e[0].timestamp).total_seconds()
            if diff <= float(window_seconds):
                w_start = sorted_e[0].timestamp
                w_end = sorted_e[-1].timestamp
                elapsed = diff

                tx_ids = distinct_txids
                net_ids = sorted(set(e.observation_fingerprint for e in sorted_e if e.observation_fingerprint))
                uni_ids = sorted(set(e.observation_id for e in sorted_e if e.observation_id))
                all_prov = sorted(set(p for e in sorted_e for p in e.provenance_ids))

                params = {
                    "motif_type": TemporalMotifType.REPEATED_IP_BROADCAST_SEQUENCE.value,
                    "window_seconds": float(window_seconds),
                    "broadcast_tx_count": len(distinct_txids),
                }

                finding_key = compute_deterministic_finding_key(
                    analysis_version=analysis_version,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF.value,
                    entity_type="IP",
                    entity_id=ip_eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=None,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=net_ids,
                    supporting_unified_observation_ids=uni_ids,
                    supporting_correlation_ids=[],
                    parameters=params,
                )

                explanation = (
                    f"Temporal motif [REPEATED_IP_BROADCAST_SEQUENCE]: {ip_eid} observed broadcasting "
                    f"{len(distinct_txids)} distinct transactions within {elapsed:.6f}s."
                )

                finding = TemporalFinding(
                    id=uuid.uuid4(),
                    analysis_run_id=analysis_run_id,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF,
                    entity_type="IP",
                    entity_id=ip_eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=None,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=net_ids,
                    supporting_unified_observation_ids=uni_ids,
                    supporting_correlation_ids=[],
                    supporting_provenance_ids=all_prov,
                    evidence_class=EvidenceClass.DERIVED,
                    explanation=explanation,
                    parameters=params,
                    deterministic_finding_key=finding_key,
                )
                findings.append(finding)

    # 3. ADDRESS_RECURRENT_ACTIVITY_BURST
    # An address participating across multiple transactions within window W
    addr_events = defaultdict(list)
    for e in events:
        if e.entity_type == "ADDRESS" or e.address:
            eid = e.entity_id if e.entity_type == "ADDRESS" else f"address:{e.address}"
            addr_events[eid].append(e)

    for addr_eid, ev_list in addr_events.items():
        distinct_txids = sorted(set(e.txid for e in ev_list if e.txid))
        if len(distinct_txids) >= 2:
            sorted_e = sorted(ev_list, key=lambda x: x.timestamp)
            diff = (sorted_e[-1].timestamp - sorted_e[0].timestamp).total_seconds()
            if diff <= float(window_seconds):
                w_start = sorted_e[0].timestamp
                w_end = sorted_e[-1].timestamp
                elapsed = diff

                tx_ids = distinct_txids
                all_prov = sorted(set(p for e in sorted_e for p in e.provenance_ids))
                sat_vals = [e.value_satoshis for e in sorted_e if e.value_satoshis is not None]
                total_sats = sum(sat_vals) if sat_vals else None

                params = {
                    "motif_type": TemporalMotifType.ADDRESS_RECURRENT_ACTIVITY_BURST.value,
                    "window_seconds": float(window_seconds),
                    "transaction_count": len(distinct_txids),
                }

                finding_key = compute_deterministic_finding_key(
                    analysis_version=analysis_version,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF.value,
                    entity_type="ADDRESS",
                    entity_id=addr_eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=[],
                    supporting_unified_observation_ids=[],
                    supporting_correlation_ids=[],
                    parameters=params,
                )

                explanation = (
                    f"Temporal motif [ADDRESS_RECURRENT_ACTIVITY_BURST]: Address {addr_eid} active across "
                    f"{len(distinct_txids)} distinct transactions within {elapsed:.6f}s."
                )

                finding = TemporalFinding(
                    id=uuid.uuid4(),
                    analysis_run_id=analysis_run_id,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF,
                    entity_type="ADDRESS",
                    entity_id=addr_eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=tx_ids,
                    supporting_network_observation_ids=[],
                    supporting_unified_observation_ids=[],
                    supporting_correlation_ids=[],
                    supporting_provenance_ids=all_prov,
                    evidence_class=EvidenceClass.DERIVED,
                    explanation=explanation,
                    parameters=params,
                    deterministic_finding_key=finding_key,
                )
                findings.append(finding)

    # 4. MULTI_OUTPUT_RAPID_DISPERSAL
    # A confirmed transaction whose output addresses are recorded within window W
    tx_to_addr_events = defaultdict(list)
    for e in events:
        if e.txid and (e.entity_type == "ADDRESS" or e.address):
            tx_to_addr_events[e.txid].append(e)

    for txid, ev_list in tx_to_addr_events.items():
        distinct_addrs = sorted(set(e.address for e in ev_list if e.address))
        if len(distinct_addrs) >= 3:
            sorted_e = sorted(ev_list, key=lambda x: x.timestamp)
            diff = (sorted_e[-1].timestamp - sorted_e[0].timestamp).total_seconds()
            if diff <= float(window_seconds):
                w_start = sorted_e[0].timestamp
                w_end = sorted_e[-1].timestamp
                elapsed = diff

                all_prov = sorted(set(p for e in sorted_e for p in e.provenance_ids))
                sat_vals = [e.value_satoshis for e in sorted_e if e.value_satoshis is not None]
                total_sats = sum(sat_vals) if sat_vals else None

                params = {
                    "motif_type": TemporalMotifType.MULTI_OUTPUT_RAPID_DISPERSAL.value,
                    "window_seconds": float(window_seconds),
                    "output_address_count": len(distinct_addrs),
                }

                entity_id_val = f"tx:{txid.lower()}"
                finding_key = compute_deterministic_finding_key(
                    analysis_version=analysis_version,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF.value,
                    entity_type="TRANSACTION",
                    entity_id=entity_id_val,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=[txid.lower()],
                    supporting_network_observation_ids=[],
                    supporting_unified_observation_ids=[],
                    supporting_correlation_ids=[],
                    parameters=params,
                )

                explanation = (
                    f"Temporal motif [MULTI_OUTPUT_RAPID_DISPERSAL]: Transaction {entity_id_val} dispersed to "
                    f"{len(distinct_addrs)} output addresses within {elapsed:.6f}s."
                )

                finding = TemporalFinding(
                    id=uuid.uuid4(),
                    analysis_run_id=analysis_run_id,
                    finding_type=TemporalFindingType.TEMPORAL_MOTIF,
                    entity_type="TRANSACTION",
                    entity_id=entity_id_val,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=len(sorted_e),
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=[txid.lower()],
                    supporting_network_observation_ids=[],
                    supporting_unified_observation_ids=[],
                    supporting_correlation_ids=[],
                    supporting_provenance_ids=all_prov,
                    evidence_class=EvidenceClass.DERIVED,
                    explanation=explanation,
                    parameters=params,
                    deterministic_finding_key=finding_key,
                )
                findings.append(finding)

    return findings
