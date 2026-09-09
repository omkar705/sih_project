"""SQLAlchemy models for Phase 9 Investigative Intelligence Layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. PRIORITY != GUILT: Investigative priority scores represent operational triage ranks
   based on corroborated multi-subsystem analytical signals. They NEVER determine guilt,
   criminality, legal culpability, or identity attribution.
2. ANOMALY != CRIME & CORRELATION != PROOF: Signals are analytical leads requiring
   human corroboration and rigorous investigative validation.
3. Multi-Run Coexistence: Unique constraint on (priority_run_id, entity_type, entity_id)
   ensures historical priority runs coexist cleanly without overwriting prior audits.
4. Deterministic Ranking: Ordered strictly by priority_score DESC, entity_id ASC.
5. Mathematical Fidelity: Priority scores, confidence values, and explanations derive
   transparently from stored signals and versioned configuration parameters.
6. Multi-Layer Provenance: Every priority and contributing signal retains root
   supporting_provenance_ids tracing back to Phase 3 authoritative evidence.
"""

from datetime import datetime
from typing import Any, List, Optional
import uuid

from sqlalchemy import (
    CHAR,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InvestigativePriorityRunModel(Base):
    """Operational audit log of investigative intelligence runs."""

    __tablename__ = "investigative_priority_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    pipeline_version: Mapped[str] = mapped_column(
        String(20), nullable=False, default="1.0.0"
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    input_scope: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="RUNNING"
    )
    total_entities_evaluated: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    priority_band_counts: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    canonical_result_hash: Mapped[Optional[str]] = mapped_column(
        CHAR(64), nullable=True
    )
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    priorities: Mapped[List["InvestigativePriorityModel"]] = relationship(
        "InvestigativePriorityModel",
        back_populates="priority_run",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_investigative_priority_runs_status", "status"),
        Index("ix_investigative_priority_runs_started_at", "started_at"),
    )


class InvestigativePriorityModel(Base):
    """Entity-level investigative priority and multi-signal triage record."""

    __tablename__ = "investigative_priorities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    priority_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigative_priority_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    priority_score: Mapped[float] = mapped_column(Float, nullable=False)
    priority_band: Mapped[str] = mapped_column(String(20), nullable=False)
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    subsystem_scores: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    active_subsystems_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    independent_evidence_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    total_signals_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_band: Mapped[str] = mapped_column(String(20), nullable=False)
    uncertainty_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    suggested_actions: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_provenance_ids: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    deterministic_priority_key: Mapped[str] = mapped_column(
        CHAR(64), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    priority_run: Mapped["InvestigativePriorityRunModel"] = relationship(
        "InvestigativePriorityRunModel", back_populates="priorities"
    )
    signals: Mapped[List["InvestigativeSignalModel"]] = relationship(
        "InvestigativeSignalModel",
        back_populates="priority",
        cascade="all, delete-orphan",
    )
    explanation: Mapped[Optional["InvestigativeExplanationModel"]] = relationship(
        "InvestigativeExplanationModel",
        back_populates="priority",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "priority_run_id",
            "entity_type",
            "entity_id",
            name="uq_investigative_priority_run_entity",
        ),
        Index("ix_investigative_priorities_run_id", "priority_run_id"),
        Index(
            "ix_investigative_priorities_entity",
            "entity_type",
            "entity_id",
        ),
        Index(
            "ix_investigative_priorities_rank",
            "priority_run_id",
            "priority_rank",
        ),
        Index(
            "ix_investigative_priorities_band",
            "priority_run_id",
            "priority_band",
        ),
        Index(
            "ix_investigative_priorities_key",
            "deterministic_priority_key",
        ),
    )


class InvestigativeSignalModel(Base):
    """Contributing atomic investigative signal extracted from analytical subsystems."""

    __tablename__ = "investigative_signals"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    priority_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigative_priorities.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    source_subsystem: Mapped[str] = mapped_column(String(20), nullable=False)
    signal_type: Mapped[str] = mapped_column(String(50), nullable=False)
    raw_value: Mapped[float] = mapped_column(Float, nullable=False)
    raw_unit: Mapped[str] = mapped_column(String(30), nullable=False)
    normalized_intensity: Mapped[float] = mapped_column(Float, nullable=False)
    normalization_method: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_class: Mapped[str] = mapped_column(String(20), nullable=False)
    analytical_description: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence_table: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True
    )
    supporting_evidence_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    supporting_provenance_ids: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    priority: Mapped["InvestigativePriorityModel"] = relationship(
        "InvestigativePriorityModel", back_populates="signals"
    )

    __table_args__ = (
        Index("ix_investigative_signals_priority_id", "priority_id"),
        Index("ix_investigative_signals_entity", "entity_type", "entity_id"),
        Index("ix_investigative_signals_subsystem", "source_subsystem"),
        Index("ix_investigative_signals_type", "signal_type"),
    )


class InvestigativeExplanationModel(Base):
    """Math-grounded 7-point investigative explanation for prioritized entity."""

    __tablename__ = "investigative_explanations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    priority_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigative_priorities.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    narrative_summary: Mapped[str] = mapped_column(Text, nullable=False)
    contributing_subsystems: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    contributing_signals: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    evidence_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    uncertainty_statement: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_actions: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    priority: Mapped["InvestigativePriorityModel"] = relationship(
        "InvestigativePriorityModel", back_populates="explanation"
    )

    __table_args__ = (
        UniqueConstraint("priority_id", name="uq_investigative_explanation_priority"),
        Index("ix_investigative_explanations_entity", "entity_type", "entity_id"),
    )
