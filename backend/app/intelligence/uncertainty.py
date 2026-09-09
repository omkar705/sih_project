"""Analytical confidence and qualitative uncertainty evaluation for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific Invariants:
1. Analytical Confidence != Probability of Guilt: Confidence measures the empirical
   soundness, completeness, and mutual consistency of analytical observations.
2. No Manufactured Probabilities: Confidence is strictly bounded and computed from
   objective factors: subsystem agreement, multi-layer completeness, and contradiction penalties.
3. Explicit Forensic Uncertainty: Every evaluation attaches qualitative caveats
   regarding endpoint != identity, anomaly != crime, and clustering limits.
"""

from typing import Any, Dict, List, Sequence, Tuple

from app.intelligence.models import (
    AtomicSignal,
    ConfidenceBand,
    IndependenceAuditResult,
    SignalSource,
)


def compute_analytical_confidence(
    independence_audit: IndependenceAuditResult,
    signals: Sequence[AtomicSignal],
    has_conflicts_or_quarantine: bool = False,
) -> Tuple[float, ConfidenceBand, Dict[str, Any]]:
    """Compute deterministic analytical confidence and generate uncertainty summary.

    Formula:
        F_agree = N_corrob / 5.0
        F_complete = 1.0 if (has_network and has_blockchain) else 0.60
        F_penalty = 0.20 if has_conflicts_or_quarantine else 0.00
        Confidence = clip(0.50 * F_agree + 0.50 * F_complete - F_penalty, 0.0, 1.0)

    Bands:
        HIGH: [0.75, 1.0]
        MODERATE: [0.40, 0.75)
        LOW: [0.0, 0.40)
    """
    # 1. Subsystem Agreement Factor
    n_corrob = independence_audit.corroborating_subsystems_count
    f_agree = min(1.0, max(0.0, float(n_corrob) / 5.0))

    # 2. Evidence Completeness Factor
    subsystem_names = {s.source_subsystem.value for s in signals}
    # Network indicators: CORRELATION or signals mentioning network
    has_network = (
        SignalSource.CORRELATION.value in subsystem_names
        or any("NETWORK" in s.signal_type or s.entity_type == "IP" for s in signals)
    )
    # Blockchain indicators: ML, TEMPORAL, BEHAVIORAL, or ADDRESS / TX entity
    has_blockchain = (
        SignalSource.BEHAVIORAL.value in subsystem_names
        or SignalSource.ML.value in subsystem_names
        or any(s.entity_type in ("TRANSACTION", "ADDRESS") for s in signals)
    )

    f_complete = 1.0 if (has_network and has_blockchain) else 0.60

    # 3. Conflict / Contradiction Penalty
    f_penalty = 0.20 if has_conflicts_or_quarantine else 0.00

    raw_confidence = (0.50 * f_agree) + (0.50 * f_complete) - f_penalty
    confidence_score = round(max(0.0, min(1.0, float(raw_confidence))), 2)

    # 4. Confidence Band Assignment
    if confidence_score >= 0.75:
        confidence_band = ConfidenceBand.HIGH
    elif confidence_score >= 0.40:
        confidence_band = ConfidenceBand.MODERATE
    else:
        confidence_band = ConfidenceBand.LOW

    # 5. Qualitative Uncertainty Caveats
    uncertainty_factors: List[str] = [
        "Network observation indicates IP communication; it does not establish human identity, physical location, or wallet ownership.",
        "Analytical anomaly score reflects statistical deviation from baseline; it does not constitute proof of illicit activity.",
    ]

    if any(s.entity_type == "ADDRESS" for s in signals):
        uncertainty_factors.append(
            "Address co-occurrence does not prove common ownership or joint control."
        )

    if any("COORDINATED" in s.signal_type for s in signals):
        uncertainty_factors.append(
            "Synchronous timing reflects temporal co-occurrence; it does not prove coordinated intent or common command."
        )

    if f_complete < 1.0:
        uncertainty_factors.append(
            "Evidence is primarily confined to a single telemetry layer; cross-layer correlation is limited."
        )

    if has_conflicts_or_quarantine:
        uncertainty_factors.append(
            "Underlying source evidence contains recorded ingestion conflicts or quarantined records."
        )

    uncertainty_summary: Dict[str, Any] = {
        "factors": {
            "agreement_factor": round(f_agree, 2),
            "completeness_factor": round(f_complete, 2),
            "conflict_penalty": round(f_penalty, 2),
        },
        "has_cross_layer_evidence": (has_network and has_blockchain),
        "has_conflicts_or_quarantine": has_conflicts_or_quarantine,
        "qualitative_caveats": uncertainty_factors,
    }

    return confidence_score, confidence_band, uncertainty_summary
