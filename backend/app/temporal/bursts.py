"""Deterministic activity burst detection engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Activity Burst: A deterministic factual concentration of activity where
   event_count >= burst_threshold within temporal window W.
2. Observed vs Derived:
   - Burst findings are DERIVED analytical measurements.
3. Non-Accusatory:
   - Burst detection describes event frequency; it NEVER asserts suspiciousness,
     criminality, or intent.
"""

from collections import defaultdict
from datetime import datetime
import uuid

from app.temporal.models import (
    EvidenceClass,
    TemporalEvent,
    TemporalFinding,
    TemporalFindingType,
)
from app.temporal.resolver import compute_deterministic_finding_key


def detect_activity_bursts(
    events: list[TemporalEvent],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    burst_threshold: int = 5,
    window_seconds: float = 30.0,
) -> list[TemporalFinding]:
    """Detect deterministic activity bursts grouped by individual entity."""
    if not events:
        return []

    # Group events by canonical entity_id
    entity_events: dict[str, list[TemporalEvent]] = defaultdict(list)
    for e in events:
        entity_events[e.entity_id].append(e)

    findings: list[TemporalFinding] = []

    for eid, e_list in entity_events.items():
        if len(e_list) < burst_threshold:
            continue

        sorted_e = sorted(e_list, key=lambda x: x.timestamp)
        n = len(sorted_e)

        # Sliding window over this entity's events
        i = 0
        while i < n:
            window_start = sorted_e[i].timestamp
            # Collect all events within [window_start, window_start + window_seconds]
            cluster = [sorted_e[i]]
            j = i + 1
            while j < n:
                diff = (sorted_e[j].timestamp - window_start).total_seconds()
                if diff <= float(window_seconds):
                    cluster.append(sorted_e[j])
                    j += 1
                else:
                    break

            if len(cluster) >= burst_threshold:
                w_start = cluster[0].timestamp
                w_end = cluster[-1].timestamp
                elapsed = (w_end - w_start).total_seconds()
                event_count = len(cluster)

                # Entity type extraction
                entity_type_str = cluster[0].entity_type

                # Supporting evidence IDs
                supporting_tx = sorted(set(e.txid for e in cluster if e.txid))
                supporting_net = sorted(set(e.observation_fingerprint for e in cluster if e.observation_fingerprint))
                supporting_uni = sorted(set(e.observation_id for e in cluster if e.observation_id))
                supporting_prov = sorted(set(p for e in cluster for p in e.provenance_ids))

                # Exact integer Satoshi sum if present
                sat_vals = [e.value_satoshis for e in cluster if e.value_satoshis is not None]
                total_sats = sum(sat_vals) if sat_vals else None

                params = {
                    "burst_threshold": int(burst_threshold),
                    "window_seconds": float(window_seconds),
                }

                finding_key = compute_deterministic_finding_key(
                    analysis_version=analysis_version,
                    finding_type=TemporalFindingType.ACTIVITY_BURST.value,
                    entity_type=entity_type_str,
                    entity_id=eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=event_count,
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=supporting_tx,
                    supporting_network_observation_ids=supporting_net,
                    supporting_unified_observation_ids=supporting_uni,
                    supporting_correlation_ids=[],
                    parameters=params,
                )

                explanation = (
                    f"Activity burst observed: {event_count} events in {elapsed:.6f}s "
                    f"for {eid} (threshold: {burst_threshold} events in {window_seconds:.1f}s)."
                )

                finding = TemporalFinding(
                    id=uuid.uuid4(),
                    analysis_run_id=analysis_run_id,
                    finding_type=TemporalFindingType.ACTIVITY_BURST,
                    entity_type=entity_type_str,
                    entity_id=eid,
                    window_start=w_start,
                    window_end=w_end,
                    event_count=event_count,
                    elapsed_seconds=elapsed,
                    value_satoshis=total_sats,
                    supporting_transaction_ids=supporting_tx,
                    supporting_network_observation_ids=supporting_net,
                    supporting_unified_observation_ids=supporting_uni,
                    supporting_correlation_ids=[],
                    supporting_provenance_ids=supporting_prov,
                    evidence_class=EvidenceClass.DERIVED,
                    explanation=explanation,
                    parameters=params,
                    deterministic_finding_key=finding_key,
                )
                findings.append(finding)
                # Advance beyond this cluster to avoid dense overlaps
                i = j
            else:
                i += 1

    return findings
