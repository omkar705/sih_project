"""Domain models, enums, and dataclasses for Phase 9 Investigative Intelligence Layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class SignalSource(str, Enum):
    """Source analytical subsystems feeding Phase 9."""

    ML = "ML"
    TEMPORAL = "TEMPORAL"
    GRAPH = "GRAPH"
    CORRELATION = "CORRELATION"
    BEHAVIORAL = "BEHAVIORAL"


class EvidenceClass(str, Enum):
    """Forensic evidence taxonomy."""

    OBSERVED = "OBSERVED"
    DERIVED = "DERIVED"
    INFERRED = "INFERRED"
    HYPOTHESIZED = "HYPOTHESIZED"


class PriorityBand(str, Enum):
    """Investigative priority triage bands."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ConfidenceBand(str, Enum):
    """Analytical confidence bands."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class EntityType(str, Enum):
    """Entity scopes evaluated by the platform."""

    IP = "IP"
    TRANSACTION = "TRANSACTION"
    ADDRESS = "ADDRESS"


@dataclass(frozen=True)
class PriorityConfiguration:
    """Versioned configuration parameters for priority scoring and normalization."""

    methodology_version: str = "1.0.0"
    weight_ml: float = 0.30
    weight_temporal: float = 0.25
    weight_graph: float = 0.15
    weight_correlation: float = 0.20
    weight_behavioral: float = 0.10
    corroboration_beta: float = 0.10  # Multiplier bonus per independent corroborated subsystem
    min_corroboration_threshold: float = 0.15  # Minimum intensity to qualify as active
    ceiling_burst: float = 20.0
    ceiling_degree: float = 50.0
    ceiling_corr: float = 10.0
    ceiling_z: float = 10.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "methodology_version": self.methodology_version,
            "weights": {
                "ML": self.weight_ml,
                "TEMPORAL": self.weight_temporal,
                "GRAPH": self.weight_graph,
                "CORRELATION": self.weight_correlation,
                "BEHAVIORAL": self.weight_behavioral,
            },
            "corroboration_beta": self.corroboration_beta,
            "min_corroboration_threshold": self.min_corroboration_threshold,
            "ceilings": {
                "ceiling_burst": self.ceiling_burst,
                "ceiling_degree": self.ceiling_degree,
                "ceiling_corr": self.ceiling_corr,
                "ceiling_z": self.ceiling_z,
            },
        }


@dataclass
class AtomicSignal:
    """Atomic analytical signal with native units and bounded intensity."""

    entity_type: str
    entity_id: str
    source_subsystem: SignalSource
    signal_type: str
    raw_value: float
    raw_unit: str
    normalized_intensity: float
    normalization_method: str
    evidence_class: EvidenceClass
    analytical_description: str
    supporting_evidence_table: Optional[str] = None
    supporting_evidence_id: Optional[str] = None
    supporting_provenance_ids: List[int] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert signal to dictionary representation."""
        return {
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "source_subsystem": self.source_subsystem.value,
            "signal_type": self.signal_type,
            "raw_value": self.raw_value,
            "raw_unit": self.raw_unit,
            "normalized_intensity": self.normalized_intensity,
            "normalization_method": self.normalization_method,
            "evidence_class": self.evidence_class.value,
            "analytical_description": self.analytical_description,
            "supporting_evidence_table": self.supporting_evidence_table,
            "supporting_evidence_id": self.supporting_evidence_id,
            "supporting_provenance_ids": sorted(list(set(self.supporting_provenance_ids))),
        }


@dataclass
class IndependenceAuditResult:
    """Provenance overlap and evidence independence audit result."""

    total_signals_count: int
    independent_evidence_count: int
    active_subsystems_count: int
    corroborating_subsystems_count: int
    subsystem_provenance_map: Dict[str, List[int]]
    dependent_subsystems: List[str]
    all_provenance_ids: List[int]


@dataclass
class FusedEntityIntelligence:
    """Entity intelligence with grouped signals and aggregated subsystem intensities."""

    entity_type: str
    entity_id: str
    signals: List[AtomicSignal]
    subsystem_intensities: Dict[str, float]
    independence_audit: IndependenceAuditResult


@dataclass
class PriorityEvaluation:
    """Priority scoring, ranking, and confidence result for an entity."""

    entity_type: str
    entity_id: str
    priority_score: float
    priority_band: PriorityBand
    priority_rank: int
    subsystem_scores: Dict[str, float]
    confidence_score: float
    confidence_band: ConfidenceBand
    uncertainty_summary: Dict[str, Any]
    suggested_actions: List[str]
    supporting_provenance_ids: List[int]
    deterministic_priority_key: str
    signals: List[AtomicSignal]


@dataclass
class ExplanationResult:
    """Forensic 7-point math-grounded explanation for a prioritized entity."""

    entity_type: str
    entity_id: str
    narrative_summary: str
    contributing_subsystems: Dict[str, Any]
    contributing_signals: List[Dict[str, Any]]
    evidence_summary: Dict[str, Any]
    uncertainty_statement: str
    recommended_actions: List[str]
