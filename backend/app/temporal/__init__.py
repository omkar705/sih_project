"""Phase 6 Temporal Intelligence Engine package exports.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.temporal.bursts import detect_activity_bursts
from app.temporal.canonical import (
    compute_canonical_temporal_result_hash,
    serialize_finding_canonical,
)
from app.temporal.cooccurrence import analyze_temporal_cooccurrence
from app.temporal.coordination import detect_coordinated_activity
from app.temporal.models import (
    EvidenceClass,
    MULTI_ENTITY_SCOPE_TOKEN,
    TemporalEvent,
    TemporalEventType,
    TemporalFinding,
    TemporalFindingType,
    TemporalMotifType,
)
from app.temporal.motifs import detect_schema_grounded_motifs
from app.temporal.repeated import detect_repeated_relationships
from app.temporal.repository import TemporalRepository
from app.temporal.resolver import (
    canonical_entity_id,
    canonical_event_id,
    compute_deterministic_finding_key,
    format_canonical_utc,
)
from app.temporal.schemas import (
    TemporalAnalysisRequest,
    TemporalAnalysisResponse,
    TemporalFindingResponse,
)
from app.temporal.service import TemporalIntelligenceService
from app.temporal.validation import (
    TemporalValidationError,
    validate_temporal_finding,
    validate_temporal_findings_batch,
)
from app.temporal.value_velocity import (
    calculate_value_velocity,
    analyze_value_velocity,
)
from app.temporal.velocity import (
    calculate_velocity,
    analyze_transaction_velocity,
)
from app.temporal.windows import (
    TimeWindow,
    generate_sliding_windows,
    is_within_window,
)

__all__ = [
    # Models & Enums
    "EvidenceClass",
    "MULTI_ENTITY_SCOPE_TOKEN",
    "TemporalEvent",
    "TemporalEventType",
    "TemporalFinding",
    "TemporalFindingType",
    "TemporalMotifType",
    # Resolver
    "canonical_entity_id",
    "canonical_event_id",
    "compute_deterministic_finding_key",
    "format_canonical_utc",
    # Windows & Velocity
    "TimeWindow",
    "is_within_window",
    "generate_sliding_windows",
    "calculate_velocity",
    "analyze_transaction_velocity",
    "calculate_value_velocity",
    "analyze_value_velocity",
    # Analyzers
    "detect_activity_bursts",
    "analyze_temporal_cooccurrence",
    "detect_repeated_relationships",
    "detect_schema_grounded_motifs",
    "detect_coordinated_activity",
    # Canonical & Validation
    "compute_canonical_temporal_result_hash",
    "serialize_finding_canonical",
    "TemporalValidationError",
    "validate_temporal_finding",
    "validate_temporal_findings_batch",
    # Repository, Schemas & Service
    "TemporalRepository",
    "TemporalAnalysisRequest",
    "TemporalAnalysisResponse",
    "TemporalFindingResponse",
    "TemporalIntelligenceService",
]
