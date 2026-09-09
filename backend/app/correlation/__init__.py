"""Phase 4 Cross-Layer Evidence Correlation Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.correlation.repository import CandidateCorrelation, CorrelationRepository
from app.correlation.rules import (
    CorrelationRunStatus,
    CorrelationType,
    EvidenceClass,
    ProvenanceRole,
    RelationshipSemantics,
    generate_correlation_key,
)
from app.correlation.schemas import CorrelationRunRequest, CorrelationRunSummary
from app.correlation.service import CorrelationEngineService

__all__ = [
    "CandidateCorrelation",
    "CorrelationRepository",
    "CorrelationEngineService",
    "CorrelationRunRequest",
    "CorrelationRunSummary",
    "CorrelationType",
    "EvidenceClass",
    "RelationshipSemantics",
    "ProvenanceRole",
    "CorrelationRunStatus",
    "generate_correlation_key",
]
