"""Deterministic investigative priority scoring and ranking for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Operational Triage, NOT Judicial Verdicts: Priority scores represent analytical review
   priority based on multi-subsystem convergence. They NEVER indicate guilt or crime.
2. Versioned Methodology: Every parameter, weight, and threshold is explicit and versioned.
3. Deterministic Ranking: Ordered strictly by priority_score DESC, entity_id ASC.
4. Anti-Double-Counting Multiplier: Corroboration multiplier applies ONLY to genuinely
   independent active subsystems verified via provenance overlap audit.
"""

from typing import Any, Dict, List, Optional, Sequence

from app.intelligence.canonical import compute_deterministic_priority_key
from app.intelligence.models import (
    AtomicSignal,
    FusedEntityIntelligence,
    PriorityBand,
    PriorityConfiguration,
    PriorityEvaluation,
    SignalSource,
)
from app.intelligence.uncertainty import compute_analytical_confidence


def assign_priority_band(score: float) -> PriorityBand:
    """Assign deterministic priority triage band based on score [0.0, 100.0]."""
    if score >= 85.0:
        return PriorityBand.CRITICAL
    if score >= 60.0:
        return PriorityBand.HIGH
    if score >= 30.0:
        return PriorityBand.MEDIUM
    return PriorityBand.LOW


def generate_suggested_actions(
    subsystem_scores: Dict[str, float],
    signals: Sequence[AtomicSignal],
    min_threshold: float = 0.15,
) -> List[str]:
    """Generate deterministic, evidence-grounded next investigative actions."""
    actions: List[str] = []

    # ML Anomaly Action
    if subsystem_scores.get(SignalSource.ML.value, 0.0) >= min_threshold:
        actions.append(
            "Inspect top post-hoc deviating feature values against empirical baselines."
        )

    # Temporal Burst / Velocity Action
    if subsystem_scores.get(SignalSource.TEMPORAL.value, 0.0) >= min_threshold:
        actions.append(
            "Examine temporal transaction clustering and broadcast intervals within identified burst windows."
        )

    # Coordinated Activity Action
    if any("COORDINATED" in s.signal_type for s in signals):
        actions.append(
            "Review participating entity IDs identified in Phase 6 coordination findings."
        )

    # Cross-Layer Correlation Action
    if subsystem_scores.get(SignalSource.CORRELATION.value, 0.0) >= min_threshold:
        actions.append(
            "Inspect correlated network peer IP observations and verify relay latency."
        )

    # Graph Connectivity Action
    if subsystem_scores.get(SignalSource.GRAPH.value, 0.0) >= min_threshold:
        actions.append(
            "Review 1-hop transaction and address neighbors in the entity graph neighborhood."
        )

    # Behavioral Feature Action
    if subsystem_scores.get(SignalSource.BEHAVIORAL.value, 0.0) >= min_threshold:
        actions.append(
            "Audit behavioral feature vector against entity-type 95th percentile baselines."
        )

    if not actions:
        actions.append(
            "Review baseline ingestion records and monitor entity for future activity."
        )

    return actions


def evaluate_entity_priority(
    fused: FusedEntityIntelligence,
    config: Optional[PriorityConfiguration] = None,
    has_conflicts_or_quarantine: bool = False,
) -> PriorityEvaluation:
    """Compute investigative priority score, band, confidence, and deterministic key for an entity."""
    cfg = config or PriorityConfiguration()

    # 1. Extract subsystem intensities
    s_ml = fused.subsystem_intensities.get(SignalSource.ML.value, 0.0)
    s_temp = fused.subsystem_intensities.get(SignalSource.TEMPORAL.value, 0.0)
    s_graph = fused.subsystem_intensities.get(SignalSource.GRAPH.value, 0.0)
    s_corr = fused.subsystem_intensities.get(SignalSource.CORRELATION.value, 0.0)
    s_beh = fused.subsystem_intensities.get(SignalSource.BEHAVIORAL.value, 0.0)

    # 2. Base weighted score
    weighted_sum = (
        (cfg.weight_ml * s_ml)
        + (cfg.weight_temporal * s_temp)
        + (cfg.weight_graph * s_graph)
        + (cfg.weight_correlation * s_corr)
        + (cfg.weight_behavioral * s_beh)
    )
    p_base = 100.0 * weighted_sum

    # 3. Independent Corroboration Multiplier
    # Multiplier applies ONLY to corroborating subsystems confirmed independent via provenance audit
    n_corrob = fused.independence_audit.corroborating_subsystems_count
    if n_corrob >= 2:
        multiplier = 1.0 + (cfg.corroboration_beta * float(n_corrob - 1))
    else:
        multiplier = 1.0

    # 4. Final bounded score
    p_final = min(100.0, max(0.0, round(p_base * multiplier, 2)))
    priority_band = assign_priority_band(p_final)

    # 5. Analytical confidence and qualitative uncertainty
    conf_score, conf_band, uncertainty_summary = compute_analytical_confidence(
        independence_audit=fused.independence_audit,
        signals=fused.signals,
        has_conflicts_or_quarantine=has_conflicts_or_quarantine,
    )

    # 6. Suggested actions
    actions = generate_suggested_actions(
        subsystem_scores=fused.subsystem_intensities,
        signals=fused.signals,
        min_threshold=cfg.min_corroboration_threshold,
    )

    # 7. Deterministic priority key
    subsystem_scores_map = {
        "ML": s_ml,
        "TEMPORAL": s_temp,
        "GRAPH": s_graph,
        "CORRELATION": s_corr,
        "BEHAVIORAL": s_beh,
    }
    deterministic_key = compute_deterministic_priority_key(
        entity_type=fused.entity_type,
        entity_id=fused.entity_id,
        priority_score=p_final,
        subsystem_scores=subsystem_scores_map,
        methodology_version=cfg.methodology_version,
        provenance_ids=fused.independence_audit.all_provenance_ids,
    )

    return PriorityEvaluation(
        entity_type=fused.entity_type,
        entity_id=fused.entity_id,
        priority_score=p_final,
        priority_band=priority_band,
        priority_rank=0,  # Assigned after ranking the collection
        subsystem_scores=subsystem_scores_map,
        confidence_score=conf_score,
        confidence_band=conf_band,
        uncertainty_summary=uncertainty_summary,
        suggested_actions=actions,
        supporting_provenance_ids=fused.independence_audit.all_provenance_ids,
        deterministic_priority_key=deterministic_key,
        signals=fused.signals,
    )


def rank_priority_evaluations(
    evaluations: Sequence[PriorityEvaluation],
) -> List[PriorityEvaluation]:
    """Sort and assign 1-indexed deterministic rank: priority_score DESC, entity_id ASC."""
    # Deterministic sort: priority_score DESC, entity_id ASC
    sorted_evals = sorted(
        evaluations,
        key=lambda e: (-e.priority_score, e.entity_id),
    )

    ranked: List[PriorityEvaluation] = []
    for rank_idx, ev in enumerate(sorted_evals, start=1):
        ranked.append(
            PriorityEvaluation(
                entity_type=ev.entity_type,
                entity_id=ev.entity_id,
                priority_score=ev.priority_score,
                priority_band=ev.priority_band,
                priority_rank=rank_idx,
                subsystem_scores=ev.subsystem_scores,
                confidence_score=ev.confidence_score,
                confidence_band=ev.confidence_band,
                uncertainty_summary=ev.uncertainty_summary,
                suggested_actions=ev.suggested_actions,
                supporting_provenance_ids=ev.supporting_provenance_ids,
                deterministic_priority_key=ev.deterministic_priority_key,
                signals=ev.signals,
            )
        )

    return ranked
