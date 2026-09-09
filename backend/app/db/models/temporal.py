"""SQLAlchemy models for Phase 6 Temporal Intelligence Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Analytical Findings, NOT Judicial Verdicts: Temporal findings are objective forensic
   measurements. They NEVER determine guilt, criminality, legal culpability, person
   identity, or wallet ownership.
2. Temporal Proximity != Causality or Common Ownership: Two events occurring close
   in time does NOT prove common actor identity, joint control, or causal linkage.
3. MULTI_ENTITY is an analytical finding scope only. It is NEVER a graph node,
   an entity type, a person, organization, or cluster.
4. Value calculations use exact integer Satoshis via PostgreSQL BIGINT and Python
   integer arithmetic.
5. Observed timestamps are observed facts; all calculated rates, window summaries,
   bursts, co-occurrences, repeated relationships, motifs, and coordination candidates
   are DERIVED analytical measurements.
"""

import uuid
from datetime import datetime
from sqlalchemy import (
    BigInteger,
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


class TemporalAnalysisRunModel(Base):
    """Operational audit log of a Phase 6 temporal intelligence analysis run.

    Lifecycle:
        RUNNING -> SUCCESS | FAILED
    """

    __tablename__ = "temporal_analysis_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    analysis_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    input_scope: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, default=dict
    )
    parameters: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    findings_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="RUNNING", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    canonical_result_hash: Mapped[str | None] = mapped_column(
        CHAR(64), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship to run-scoped findings
    findings: Mapped[list["TemporalFindingModel"]] = relationship(
        "TemporalFindingModel",
        back_populates="run",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_temporal_analysis_runs_status", "status"),
        Index("ix_temporal_analysis_runs_started_at", "started_at"),
    )


class TemporalFindingModel(Base):
    """Evidence-grounded temporal analytical finding persisted in PostgreSQL.

    Invariants:
    - Run-scoped uniqueness: UNIQUE (analysis_run_id, deterministic_finding_key)
    - deterministic_finding_key: SHA-256 over 14 canonical fields
    - MULTI_ENTITY finding scope: entity_type='MULTI_ENTITY', entity_id='MULTI_ENTITY'
      (fixed analytical scope token only; actual participating entity IDs in parameters['participating_entity_ids'])
    - Value velocity: exact integer Satoshis in value_satoshis (BIGINT)
    """

    __tablename__ = "temporal_findings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    analysis_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("temporal_analysis_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    finding_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    window_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    window_end: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    event_count: Mapped[int] = mapped_column(Integer, nullable=False)
    elapsed_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    value_satoshis: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    supporting_transaction_ids: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_network_observation_ids: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_unified_observation_ids: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_correlation_ids: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_provenance_ids: Mapped[list] = mapped_column(
        JSONB, nullable=False, default=list
    )
    evidence_class: Mapped[str] = mapped_column(String(20), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    parameters: Mapped[dict] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    deterministic_finding_key: Mapped[str] = mapped_column(
        CHAR(64), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship to operational run
    run: Mapped["TemporalAnalysisRunModel"] = relationship(
        "TemporalAnalysisRunModel", back_populates="findings"
    )

    __table_args__ = (
        UniqueConstraint(
            "analysis_run_id",
            "deterministic_finding_key",
            name="uq_temporal_findings_run_key",
        ),
        Index("ix_temporal_findings_run_id", "analysis_run_id"),
        Index("ix_temporal_findings_type", "finding_type"),
        Index("ix_temporal_findings_entity", "entity_type", "entity_id"),
        Index("ix_temporal_findings_window", "window_start", "window_end"),
        Index("ix_temporal_findings_finding_key", "deterministic_finding_key"),
    )
