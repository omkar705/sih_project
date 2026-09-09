"""Stage contracts and run manifest schemas for Phase 12 Pipeline Orchestration.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field


class StageName(str, Enum):
    """Explicit stage identifiers across the end-to-end investigative pipeline."""

    INGESTION_AND_VALIDATION = "INGESTION_AND_VALIDATION"
    PERSISTENCE = "PERSISTENCE"
    CORRELATION = "CORRELATION"
    GRAPH = "GRAPH"
    TEMPORAL = "TEMPORAL"
    FEATURES = "FEATURES"
    ML = "ML"
    INTELLIGENCE = "INTELLIGENCE"


class StageStatus(str, Enum):
    """Execution status for an individual pipeline stage."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class PipelineStatus(str, Enum):
    """Composite status of the end-to-end pipeline execution."""

    SUCCESS = "SUCCESS"
    PARTIAL_FAILURE = "PARTIAL_FAILURE"
    FATAL_FAILURE = "FATAL_FAILURE"


class StageContract(BaseModel):
    """Explicit, typed execution contract for a single pipeline stage."""

    stage_name: StageName
    run_id: Optional[str] = None
    status: StageStatus = StageStatus.PENDING
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    input_scope: Dict[str, Any] = Field(default_factory=dict)
    output_scope: Dict[str, Any] = Field(default_factory=dict)
    record_counts: Dict[str, int] = Field(default_factory=dict)
    result_hash: Optional[str] = None
    error_diagnostics: Optional[Dict[str, Any]] = None
    provenance_references: List[str] = Field(default_factory=list)

    def mark_running(self) -> None:
        """Mark stage as actively executing."""
        self.status = StageStatus.RUNNING
        self.start_time = datetime.now(timezone.utc)

    def mark_completed(
        self,
        run_id: Optional[str] = None,
        output_scope: Optional[Dict[str, Any]] = None,
        record_counts: Optional[Dict[str, int]] = None,
        result_hash: Optional[str] = None,
        provenance_references: Optional[List[str]] = None,
    ) -> None:
        """Mark stage as cleanly completed."""
        self.status = StageStatus.COMPLETED
        self.end_time = datetime.now(timezone.utc)
        if self.start_time:
            self.duration_seconds = max(
                0.0, (self.end_time - self.start_time).total_seconds()
            )
        if run_id:
            self.run_id = run_id
        if output_scope:
            self.output_scope = output_scope
        if record_counts:
            self.record_counts = record_counts
        if result_hash:
            self.result_hash = result_hash
        if provenance_references:
            self.provenance_references = provenance_references

    def mark_failed(
        self,
        error: Exception,
        run_id: Optional[str] = None,
        diagnostics: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Mark stage as failed with explicit diagnostics."""
        self.status = StageStatus.FAILED
        self.end_time = datetime.now(timezone.utc)
        if self.start_time:
            self.duration_seconds = max(
                0.0, (self.end_time - self.start_time).total_seconds()
            )
        if run_id:
            self.run_id = run_id
        diag = diagnostics or {}
        diag.update(
            {
                "error_type": error.__class__.__name__,
                "error_message": str(error),
            }
        )
        self.error_diagnostics = diag

    def mark_skipped(self, reason: str) -> None:
        """Mark stage as skipped due to upstream failure."""
        self.status = StageStatus.SKIPPED
        self.error_diagnostics = {"skip_reason": reason}


class PipelineRunManifest(BaseModel):
    """Machine-readable, immutable audit manifest for an end-to-end pipeline run."""

    pipeline_run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    dataset_name: str
    dataset_hash: str
    seed: Optional[int] = None
    overall_status: PipelineStatus = PipelineStatus.SUCCESS
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    total_duration_seconds: float = 0.0
    stages: Dict[str, StageContract] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def finalize(self) -> None:
        """Compute total duration and determine composite overall status."""
        self.end_time = datetime.now(timezone.utc)
        if self.start_time:
            self.total_duration_seconds = max(
                0.0, (self.end_time - self.start_time).total_seconds()
            )
        failed_count = sum(
            1 for s in self.stages.values() if s.status == StageStatus.FAILED
        )
        completed_count = sum(
            1 for s in self.stages.values() if s.status == StageStatus.COMPLETED
        )

        if failed_count == 0:
            self.overall_status = PipelineStatus.SUCCESS
        elif completed_count > 0:
            self.overall_status = PipelineStatus.PARTIAL_FAILURE
        else:
            self.overall_status = PipelineStatus.FATAL_FAILURE
