"""Math-grounded 7-point investigative explanation generation for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Forensic Invariants:
1. Mathematical Fidelity: Narrative summary and numbers derive directly from stored
   priority scores, subsystem intensities, and active weights.
2. 7-Point Structure: Answers WHY, WHICH, WHAT (evidence), WHEN, WHAT (taxonomy),
   WHAT (uncertainty), and NEXT (recommended actions).
3. Zero Generative Hallucination: Built deterministically without external LLMs.
"""

from typing import Any, Dict, List

from app.intelligence.models import (
    EvidenceClass,
    ExplanationResult,
    PriorityEvaluation,
)


def generate_investigative_explanation(
    evaluation: PriorityEvaluation,
    time_window_start: str = "N/A",
    time_window_end: str = "N/A",
) -> ExplanationResult:
    """Generate a mathematically faithful, forensic 7-point explanation for an entity."""
    # Active subsystems with non-zero intensity
    active_subs = [
        k for k, v in evaluation.subsystem_scores.items() if v > 0.0
    ]
    active_subs_str = ", ".join(active_subs) if active_subs else "None"

    # 1. WHY prioritized?
    narrative_summary = (
        f"Entity '{evaluation.entity_id}' ({evaluation.entity_type}) is prioritized as "
        f"{evaluation.priority_band.value} with an Investigative Priority Score of "
        f"{evaluation.priority_score:.2f} (Rank: {evaluation.priority_rank}). "
        f"Prioritization reflects analytical signal convergence across {len(active_subs)} "
        f"active subsystem(s): {active_subs_str}, backed by "
        f"{len(evaluation.supporting_provenance_ids)} independent Phase 3 source evidence record(s). "
        f"Analytical confidence is assessed as {evaluation.confidence_band.value} "
        f"({evaluation.confidence_score:.2f})."
    )

    # 2. WHICH signals contributed?
    contributing_signals: List[Dict[str, Any]] = []
    for s in evaluation.signals:
        contributing_signals.append(
            {
                "subsystem": s.source_subsystem.value,
                "signal_type": s.signal_type,
                "raw_value": s.raw_value,
                "raw_unit": s.raw_unit,
                "normalized_intensity": s.normalized_intensity,
                "normalization_method": s.normalization_method,
                "evidence_class": s.evidence_class.value,
                "description": s.analytical_description,
                "supporting_evidence_table": s.supporting_evidence_table,
                "supporting_evidence_id": s.supporting_evidence_id,
            }
        )

    # 3. WHAT evidence supports each signal & 4. WHEN did activity occur?
    observed_count = sum(1 for s in evaluation.signals if s.evidence_class == EvidenceClass.OBSERVED)
    derived_count = sum(1 for s in evaluation.signals if s.evidence_class == EvidenceClass.DERIVED)
    inferred_count = sum(1 for s in evaluation.signals if s.evidence_class == EvidenceClass.INFERRED)

    evidence_summary: Dict[str, Any] = {
        "total_signals": len(evaluation.signals),
        "supporting_provenance_count": len(evaluation.supporting_provenance_ids),
        "supporting_provenance_ids": evaluation.supporting_provenance_ids,
        "taxonomy_breakdown": {
            "OBSERVED": observed_count,
            "DERIVED": derived_count,
            "INFERRED": inferred_count,
        },
        "time_window": {
            "window_start": time_window_start,
            "window_end": time_window_end,
        },
    }

    # 6. WHAT remains uncertain?
    uncertainty_caveats = evaluation.uncertainty_summary.get("qualitative_caveats", [])
    uncertainty_statement = (
        "Forensic Limitations & Uncertainty: "
        + " ".join(uncertainty_caveats)
    )

    return ExplanationResult(
        entity_type=evaluation.entity_type,
        entity_id=evaluation.entity_id,
        narrative_summary=narrative_summary,
        contributing_subsystems=evaluation.subsystem_scores,
        contributing_signals=contributing_signals,
        evidence_summary=evidence_summary,
        uncertainty_statement=uncertainty_statement,
        recommended_actions=evaluation.suggested_actions,
    )
