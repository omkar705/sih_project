"""Multi-signal evidence fusion engine for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Canonical Entity Grouping: Groups all extracted atomic signals by (entity_type, entity_id).
2. Peak Subsystem Intensity: Computes peak intensity per subsystem via max(I_s) to avoid
   inflating intensity from multiple redundant derivations of the same phenomenon.
3. Independence Integration: Feeds grouped signals and intensities directly into the
   provenance overlap audit to determine genuine independent evidence.
"""

from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

from app.intelligence.independence import audit_evidence_independence
from app.intelligence.models import (
    AtomicSignal,
    FusedEntityIntelligence,
    PriorityConfiguration,
    SignalSource,
)


def fuse_signals(
    signals: Sequence[AtomicSignal],
    config: Optional[PriorityConfiguration] = None,
) -> Dict[Tuple[str, str], FusedEntityIntelligence]:
    """Fuse multi-subsystem atomic signals into consolidated entity intelligence.

    Args:
        signals: Collection of atomic signals across all evaluated entities.
        config: Versioned priority and normalization configuration.

    Returns:
        Mapping of (entity_type, entity_id) to FusedEntityIntelligence.
    """
    cfg = config or PriorityConfiguration()

    # 1. Group signals by canonical entity
    grouped: Dict[Tuple[str, str], List[AtomicSignal]] = defaultdict(list)
    for sig in signals:
        key = (str(sig.entity_type).strip().upper(), str(sig.entity_id).strip())
        grouped[key].append(sig)

    fused_entities: Dict[Tuple[str, str], FusedEntityIntelligence] = {}

    for (e_type, e_id), entity_signals in grouped.items():
        # 2. Compute peak intensity per subsystem
        # s_K = max(I_s) for s in S_K (0.0 if no signals for subsystem)
        subsystem_intensities: Dict[str, float] = {
            source.value: 0.0 for source in SignalSource
        }

        for sig in entity_signals:
            sub_name = sig.source_subsystem.value
            current_max = subsystem_intensities.get(sub_name, 0.0)
            if sig.normalized_intensity > current_max:
                subsystem_intensities[sub_name] = round(sig.normalized_intensity, 4)

        # 3. Perform provenance overlap and independence audit
        independence_audit = audit_evidence_independence(
            signals=entity_signals,
            subsystem_intensities=subsystem_intensities,
            min_corroboration_threshold=cfg.min_corroboration_threshold,
        )

        fused_entities[(e_type, e_id)] = FusedEntityIntelligence(
            entity_type=e_type,
            entity_id=e_id,
            signals=entity_signals,
            subsystem_intensities=subsystem_intensities,
            independence_audit=independence_audit,
        )

    return fused_entities
