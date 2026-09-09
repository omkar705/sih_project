"""SQLAlchemy models for Phase 4 Cross-Layer Evidence Correlation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Strict Boundary & Scientific Invariants:
1. Evidence Linkage, NOT Attribution: Correlation records deterministic co-occurrence
   in observed data. It NEVER asserts or implies guilt, legal culpability, person
   identity, or wallet ownership.
2. IP != Person / IP != Wallet Owner.
3. Network Observation != Transaction Origin.
4. Preserves complete M:N provenance across multiple ingestion runs and files.
5. In strict compliance with scientific isolation principles, these models contain zero
   ground-truth simulation labels (scenario_id, behavioral_label, rationale).
"""

import uuid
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
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.db.base import Base


class CorrelationRunModel(Base):
    """Audit log of a Phase 4 cross-layer correlation execution run.
    
    Lifecycle:
        RUNNING -> SUCCESS | PARTIAL_SUCCESS | FAILED
    
    completed_at and duration_ms remain NULL while the run is executing.
    """

    __tablename__ = "correlation_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    rule_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    started_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    candidates_evaluated: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    correlations_created: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    correlations_duplicate: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), default="RUNNING", nullable=False, index=True
    )  # RUNNING, SUCCESS, PARTIAL_SUCCESS, FAILED
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    run_summary: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    correlations = relationship(
        "EvidenceCorrelationModel",
        back_populates="correlation_run",
        passive_deletes=True,
    )


class EvidenceCorrelationModel(Base):
    """Forensic correlation linking evidence records across blockchain and network layers.
    
    Deterministic correlation identity using SHA-256; duplicate execution is
    prevented by the deterministic key and database uniqueness constraint, with
    standard cryptographic collision resistance.
    """

    __tablename__ = "evidence_correlations"
    __table_args__ = (
        UniqueConstraint("correlation_id", name="uq_evidence_correlations_correlation_id"),
        UniqueConstraint("correlation_key", name="uq_evidence_correlations_key"),
        Index("ix_evidence_correlations_source", "source_entity_type", "source_entity_id"),
        Index("ix_evidence_correlations_target", "target_entity_type", "target_entity_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), default=uuid.uuid4, nullable=False, index=True
    )
    correlation_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    evidence_class: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # 'OBSERVED', 'DERIVED'
    source_entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    source_entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    target_entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    intermediate_entity_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    intermediate_entity_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )
    relationship_semantics: Mapped[str] = mapped_column(String(100), nullable=False)
    correlation_rule_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    correlation_key: Mapped[str] = mapped_column(
        CHAR(64), nullable=False, index=True
    )
    correlation_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("correlation_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    correlation_run = relationship("CorrelationRunModel", back_populates="correlations")
    evidence_links = relationship(
        "CorrelationEvidenceLinkModel",
        back_populates="correlation",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CorrelationEvidenceLinkModel(Base):
    """Forensic junction table connecting a correlation to ALL supporting provenance records.
    
    Ensures that when an entity originated across multiple ingestion files/runs,
    every authoritative provenance record is linked without arbitrary single-record truncation.
    """

    __tablename__ = "correlation_evidence_links"
    __table_args__ = (
        UniqueConstraint(
            "correlation_id",
            "record_provenance_id",
            "role",
            name="uq_correlation_evidence_link",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    correlation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_correlations.correlation_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    record_provenance_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("record_provenance.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(
        String(30), nullable=False
    )  # 'SOURCE_EVIDENCE', 'TARGET_EVIDENCE', 'INTERMEDIATE_EVIDENCE'
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    correlation = relationship(
        "EvidenceCorrelationModel", back_populates="evidence_links"
    )
    provenance_record = relationship("RecordProvenanceModel")
