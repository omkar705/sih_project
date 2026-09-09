"""Evidence independence and provenance overlap audit for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific Principle:
A single underlying observation processed by multiple analytical subsystems
(e.g., Observation -> Correlation -> Graph Edge -> Temporal Burst -> Behavioral Feature -> ML Anomaly)
must NOT automatically become multiple independent pieces of evidence.

Provenance overlap analysis distinguishes SIGNAL COUNT from INDEPENDENT EVIDENCE COUNT.
"""

from typing import Dict, List, Sequence, Set

from app.intelligence.models import (
    AtomicSignal,
    IndependenceAuditResult,
    SignalSource,
)


def audit_evidence_independence(
    signals: Sequence[AtomicSignal],
    subsystem_intensities: Dict[str, float],
    min_corroboration_threshold: float = 0.15,
) -> IndependenceAuditResult:
    """Audit provenance overlap across subsystems to prevent artificial double-counting.

    Args:
        signals: Extracted atomic signals for an entity.
        subsystem_intensities: Aggregated intensity per subsystem (0.0 to 1.0).
        min_corroboration_threshold: Minimum intensity to qualify as an active subsystem.

    Returns:
        IndependenceAuditResult containing independent evidence count, corroborating subsystems,
        and identified dependent derivations.
    """
    # 1. Map each subsystem to its union of supporting Phase 3 provenance IDs
    subsystem_prov_map: Dict[str, Set[int]] = {s.value: set() for s in SignalSource}
    for signal in signals:
        sub_name = signal.source_subsystem.value
        if sub_name in subsystem_prov_map:
            for p in signal.supporting_provenance_ids:
                try:
                    subsystem_prov_map[sub_name].add(int(p))
                except (ValueError, TypeError):
                    pass

    # 2. Total unique Phase 3 provenance records across all signals
    all_provenance: Set[int] = set()
    for prov_set in subsystem_prov_map.values():
        all_provenance.update(prov_set)

    # 3. Identify active subsystems meeting the minimum intensity threshold
    # Sort active subsystems deterministically: highest intensity first, then alphabetically
    active_subsystems = [
        sub
        for sub, intensity in subsystem_intensities.items()
        if intensity >= min_corroboration_threshold
    ]
    active_subsystems.sort(
        key=lambda sub: (-round(subsystem_intensities.get(sub, 0.0), 4), sub)
    )

    # 4. Greedy independent corroboration check
    covered_provenance: Set[int] = set()
    corroborating_subsystems: List[str] = []
    dependent_subsystems: List[str] = []

    for sub in active_subsystems:
        prov = subsystem_prov_map.get(sub, set())
        if len(prov) == 0:
            # Subsystem has no recorded provenance records (e.g., purely structural graph metric)
            corroborating_subsystems.append(sub)
        else:
            new_prov = prov - covered_provenance
            if len(covered_provenance) == 0:
                # First subsystem establishing the evidence baseline
                corroborating_subsystems.append(sub)
                covered_provenance.update(prov)
            elif len(new_prov) > 0:
                # Subsystem introduces genuinely independent evidence records
                corroborating_subsystems.append(sub)
                covered_provenance.update(new_prov)
            else:
                # 100% provenance overlap with already-accounted subsystems -> Dependent derivation
                dependent_subsystems.append(sub)

    return IndependenceAuditResult(
        total_signals_count=len(signals),
        independent_evidence_count=len(all_provenance),
        active_subsystems_count=len(active_subsystems),
        corroborating_subsystems_count=len(corroborating_subsystems),
        subsystem_provenance_map={k: sorted(list(v)) for k, v in subsystem_prov_map.items()},
        dependent_subsystems=sorted(dependent_subsystems),
        all_provenance_ids=sorted(list(all_provenance)),
    )
