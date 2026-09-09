"""Pydantic schemas for Phase 4 Cross-Layer Correlation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Dict, List, Optional
import uuid
from pydantic import BaseModel, Field

from app.correlation.rules import CorrelationType


class CorrelationRunRequest(BaseModel):
    """Execution request schema for cross-layer evidence correlation."""

    rule_version: str = Field(
        default="1.0.0", description="Semantic rule specification version"
    )
    correlation_types: Optional[List[CorrelationType]] = Field(
        default=None,
        description="Optional subset of correlation types to run (defaults to all 6 rules if None)",
    )


class CorrelationRunSummary(BaseModel):
    """Audit summary report schema for a completed or failed correlation run."""

    run_id: uuid.UUID
    rule_version: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[float] = None
    candidates_evaluated: int = 0
    correlations_created: int = 0
    correlations_duplicate: int = 0
    counts_by_type: Dict[str, int] = Field(default_factory=dict)
    error_message: Optional[str] = None
