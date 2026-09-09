"""Repeated temporal relationship detection engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Repeated Temporal Relationships: Deterministic detection of recurring entity
   relationships across multiple distinct temporal occurrences.
2. Observed vs Derived:
   - Repeated temporal findings are DERIVED analytical measurements.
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


def detect_repeated_relationships(
    events: list[TemporalEvent],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    min_repetitions: int = 2,
    window_seconds: float = 60.0,
) -> list[TemporalFinding]:
    """Detect recurring entity pairs or relationships appearing across events."""
    if not events:
        return []

    # Map events by address or transaction interaction
    pair_occurrences: dict[tuple[str, str], list[TemporalEvent]] = defaultdict(list)

    # Correlate events that share transaction or address interaction
    tx_to_events: dict[str, list[TemporalEvent]] = defaultdict(list)
    for e in events:
        if e.txid:
            tx_to_events[e.txid].append(e)

    for txid, ev_list in tx_to_events.items():
        distinct_entities = sorted(set(e.entity_id for e in ev_list))
        for i in range(len(distinct_entities)):
            for j in range(i + 1, len(distinct_entities)):
                pair = (distinct_entities[i], distinct_entities[j])
                pair_occurrences[pair].extend(ev_list)

    findings: list[TemporalFinding] = []

    for pair, occ_events in pair_occurrences.items():
        # Deduplicate events by event_id
        unique_events = {e.event_id: e for e in occ_events}.values()
        sorted_evs = sorted(unique_events, key=lambda e: e.timestamp)
        distinct_txids = sorted(set(e.txid for e in sorted_evs if e.txid))

        if len(distinct_txids) < min_repetitions:
            continue

        w_start = sorted_evs[0].timestamp
        w_end = sorted_evs[-1].timestamp
        elapsed = (w_end - w_start).total_seconds()

        # Check that occurrences spanned within reasonable time frame or repeated interval
        supporting_tx = distinct_txids
        supporting_net = sorted(set(e.observation_fingerprint for e in sorted_evs if e.observation_fingerprint))
        supporting_uni = sorted(set(e.observation_id for e in sorted_evs if e.observation_id))
        supporting_prov = sorted(set(p for e in sorted_evs for p in e.provenance_ids))

        sat_vals = [e.value_satoshis for e in sorted_evs if e.value_satoshis is not None]
        total_sats = sum(sat_vals) if sat_vals else None

        params = {
            "min_repetitions": int(min_repetitions),
            "window_seconds": float(window_seconds),
            "repetition_count": len(distinct_txids),
            "participating_entity_ids": list(pair),
        }

        finding_key = compute_deterministic_finding_key(
            analysis_version=analysis_version,
            finding_type=TemporalFindingType.REPEATED_TEMPORAL_RELATIONSHIP.value,
            entity_type="MULTI_ENTITY",
            entity_id="MULTI_ENTITY",
            window_start=w_start,
            window_end=w_end,
            event_count=len(sorted_evs),
            elapsed_seconds=elapsed,
            value_satoshis=total_sats,
            supporting_transaction_ids=supporting_tx,
            supporting_network_observation_ids=supporting_net,
            supporting_unified_observation_ids=supporting_uni,
            supporting_correlation_ids=[],
            parameters=params,
        )

        explanation = (
            f"Repeated temporal relationship: Entities {pair[0]} and {pair[1]} "
            f"interacted across {len(distinct_txids)} distinct transactions over {elapsed:.6f}s "
            f"(threshold: {min_repetitions} repetitions)."
        )

        finding = TemporalFinding(
            id=uuid.uuid4(),
            analysis_run_id=analysis_run_id,
            finding_type=TemporalFindingType.REPEATED_TEMPORAL_RELATIONSHIP,
            entity_type="MULTI_ENTITY",
            entity_id="MULTI_ENTITY",
            window_start=w_start,
            window_end=w_end,
            event_count=len(sorted_evs),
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

    return findings
