"""Temporal co-occurrence analyzer for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Temporal Proximity != Causality or Common Ownership:
   - Co-occurrence records objective factual proximity grounded in Phase 4 correlations.
   - It NEVER proves or implies common ownership, joint control, or legal culpability.
2. Mandatory Disclaimer:
   - All co-occurrence findings must include the explicit non-causal disclaimer.
3. Observed vs Derived:
   - Co-occurrence is a DERIVED analytical measurement.
"""

from datetime import datetime
import uuid

from app.temporal.models import (
    EvidenceClass,
    TemporalEvent,
    TemporalFinding,
    TemporalFindingType,
)
from app.temporal.resolver import compute_deterministic_finding_key

CO_OCCURRENCE_DISCLAIMER = (
    "Temporal co-occurrence based on observation within temporal window. "
    "Does NOT imply common actor, shared ownership, joint control, or causal relationship."
)


def analyze_temporal_cooccurrence(
    events: list[TemporalEvent],
    correlation_records: list[dict],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    window_seconds: float = 30.0,
) -> list[TemporalFinding]:
    """Analyze events for temporal co-occurrence grounded in Phase 4 correlations.

    correlation_records is a list of dicts with:
    - correlation_id: str
    - source_entity_id: str
    - target_entity_id: str
    - correlation_type: str
    - provenance_ids: list[str]
    """
    if not events or not correlation_records:
        return []

    # Map entity_id -> events
    entity_events: dict[str, list[TemporalEvent]] = {}
    for e in events:
        entity_events.setdefault(e.entity_id, []).append(e)

    findings: list[TemporalFinding] = []

    # Check each correlated pair
    for corr in correlation_records:
        src = corr["source_entity_id"]
        tgt = corr["target_entity_id"]
        corr_id = str(corr["correlation_id"])
        corr_prov = [str(p) for p in corr.get("provenance_ids", [])]

        if src not in entity_events or tgt not in entity_events:
            continue

        src_evs = entity_events[src]
        tgt_evs = entity_events[tgt]

        # Find pair within window_seconds
        for s_e in src_evs:
            for t_e in tgt_evs:
                diff = abs((s_e.timestamp - t_e.timestamp).total_seconds())
                if diff <= float(window_seconds):
                    w_start = min(s_e.timestamp, t_e.timestamp)
                    w_end = max(s_e.timestamp, t_e.timestamp)
                    elapsed = diff

                    pair_entities = sorted([src, tgt])
                    canonical_id = f"{pair_entities[0]}<->{pair_entities[1]}"

                    tx_ids = sorted(set(tx for e in (s_e, t_e) if e.txid for tx in [e.txid]))
                    net_ids = sorted(set(fp for e in (s_e, t_e) if e.observation_fingerprint for fp in [e.observation_fingerprint]))
                    uni_ids = sorted(set(uid for e in (s_e, t_e) if e.observation_id for uid in [e.observation_id]))
                    all_prov = sorted(set(p for e in (s_e, t_e) for p in e.provenance_ids).union(corr_prov))

                    sat_vals = [e.value_satoshis for e in (s_e, t_e) if e.value_satoshis is not None]
                    total_sats = sum(sat_vals) if sat_vals else None

                    params = {
                        "window_seconds": float(window_seconds),
                        "correlation_id": corr_id,
                        "correlation_type": corr.get("correlation_type", "CORRELATION"),
                        "participating_entity_ids": pair_entities,
                    }

                    finding_key = compute_deterministic_finding_key(
                        analysis_version=analysis_version,
                        finding_type=TemporalFindingType.TEMPORAL_CO_OCCURRENCE.value,
                        entity_type="MULTI_ENTITY",
                        entity_id="MULTI_ENTITY",
                        window_start=w_start,
                        window_end=w_end,
                        event_count=2,
                        elapsed_seconds=elapsed,
                        value_satoshis=total_sats,
                        supporting_transaction_ids=tx_ids,
                        supporting_network_observation_ids=net_ids,
                        supporting_unified_observation_ids=uni_ids,
                        supporting_correlation_ids=[corr_id],
                        parameters=params,
                    )

                    explanation = (
                        f"Temporal co-occurrence: {src} and {tgt} co-occurred within {elapsed:.6f}s "
                        f"(window: {window_seconds:.1f}s) backed by correlation {corr_id}. "
                        f"{CO_OCCURRENCE_DISCLAIMER}"
                    )

                    finding = TemporalFinding(
                        id=uuid.uuid4(),
                        analysis_run_id=analysis_run_id,
                        finding_type=TemporalFindingType.TEMPORAL_CO_OCCURRENCE,
                        entity_type="MULTI_ENTITY",
                        entity_id="MULTI_ENTITY",
                        window_start=w_start,
                        window_end=w_end,
                        event_count=2,
                        elapsed_seconds=elapsed,
                        value_satoshis=total_sats,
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
                    break  # One finding per correlated pair match

    return findings
