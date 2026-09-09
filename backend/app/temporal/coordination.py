"""Coordinated activity detection engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. MULTI_ENTITY Scope Semantics:
   - For a coordinated multi-entity finding:
     entity_type = "MULTI_ENTITY"
     entity_id   = "MULTI_ENTITY"
   - "MULTI_ENTITY" in entity_id is a fixed analytical SCOPE TOKEN only.
   - It MUST NOT be interpreted anywhere as:
     - a graph node ID
     - an entity ID
     - a cluster
     - a combined entity
     - an identity (person, organization, or wallet)
2. Canonical Participant Storage:
   - Actual participating entities MUST be stored in:
     parameters["participating_entity_ids"]
     as a sorted canonical list: ["ip:192.0.2.1", "ip:198.51.100.2", ...]
3. Finding Key Determinism:
   - Finding key MUST incorporate the canonical sorted participant entity IDs,
     NEVER merely the literal "MULTI_ENTITY" token.
4. Mandatory Non-Attribution Disclaimer:
   - "Coordinated activity candidate based on temporal proximity. Does NOT imply common actor, shared ownership, or joint control."
"""

from datetime import datetime
import uuid

from app.temporal.models import (
    EvidenceClass,
    MULTI_ENTITY_SCOPE_TOKEN,
    TemporalEvent,
    TemporalFinding,
    TemporalFindingType,
)
from app.temporal.resolver import compute_deterministic_finding_key

COORDINATION_DISCLAIMER = (
    "Coordinated activity candidate based on temporal proximity within window. "
    "Does NOT imply common actor, shared ownership, or joint control."
)


def detect_coordinated_activity(
    events: list[TemporalEvent],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    min_entities: int = 2,
    window_seconds: float = 30.0,
) -> list[TemporalFinding]:
    """Detect candidate coordinated activity across multiple distinct entities.

    Invariants:
    - entity_type = "MULTI_ENTITY"
    - entity_id = "MULTI_ENTITY" (fixed analytical scope token only)
    - parameters["participating_entity_ids"] = sorted list of individual canonical IDs
    - NO graph node is created; Phase 5 graph remains strictly IP, TRANSACTION, ADDRESS.
    """
    if not events:
        return []

    sorted_events = sorted(events, key=lambda e: e.timestamp)
    n = len(sorted_events)
    findings: list[TemporalFinding] = []

    i = 0
    while i < n:
        cluster = [sorted_events[i]]
        start_t = sorted_events[i].timestamp
        j = i + 1
        while j < n:
            diff = (sorted_events[j].timestamp - start_t).total_seconds()
            if diff <= float(window_seconds):
                cluster.append(sorted_events[j])
                j += 1
            else:
                break

        distinct_entity_ids = sorted(set(e.entity_id for e in cluster))

        if len(distinct_entity_ids) >= min_entities:
            w_start = cluster[0].timestamp
            w_end = cluster[-1].timestamp
            elapsed = (w_end - w_start).total_seconds()

            supporting_tx = sorted(set(e.txid for e in cluster if e.txid))
            supporting_net = sorted(set(e.observation_fingerprint for e in cluster if e.observation_fingerprint))
            supporting_uni = sorted(set(e.observation_id for e in cluster if e.observation_id))
            supporting_prov = sorted(set(p for e in cluster for p in e.provenance_ids))

            sat_vals = [e.value_satoshis for e in cluster if e.value_satoshis is not None]
            total_sats = sum(sat_vals) if sat_vals else None

            params = {
                "min_entities": int(min_entities),
                "window_seconds": float(window_seconds),
                "participating_entity_ids": distinct_entity_ids,
            }

            finding_key = compute_deterministic_finding_key(
                analysis_version=analysis_version,
                finding_type=TemporalFindingType.COORDINATED_ACTIVITY_CANDIDATE.value,
                entity_type=MULTI_ENTITY_SCOPE_TOKEN,
                entity_id=MULTI_ENTITY_SCOPE_TOKEN,
                window_start=w_start,
                window_end=w_end,
                event_count=len(cluster),
                elapsed_seconds=elapsed,
                value_satoshis=total_sats,
                supporting_transaction_ids=supporting_tx,
                supporting_network_observation_ids=supporting_net,
                supporting_unified_observation_ids=supporting_uni,
                supporting_correlation_ids=[],
                parameters=params,
            )

            explanation = (
                f"Coordinated activity candidate: {len(distinct_entity_ids)} distinct entities "
                f"({', '.join(distinct_entity_ids)}) active across {len(cluster)} events within {elapsed:.6f}s "
                f"(window: {window_seconds:.1f}s). {COORDINATION_DISCLAIMER}"
            )

            finding = TemporalFinding(
                id=uuid.uuid4(),
                analysis_run_id=analysis_run_id,
                finding_type=TemporalFindingType.COORDINATED_ACTIVITY_CANDIDATE,
                entity_type=MULTI_ENTITY_SCOPE_TOKEN,
                entity_id=MULTI_ENTITY_SCOPE_TOKEN,
                window_start=w_start,
                window_end=w_end,
                event_count=len(cluster),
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
            i = j
        else:
            i += 1

    return findings
