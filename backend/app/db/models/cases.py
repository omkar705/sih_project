"""SQLAlchemy models for Phase 11 Investigation Workspace + Case Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Forensic Invariants:
1. WORKFLOW PRIORITY != GUILT: Case priority represents operational workflow urgency
   (e.g., triage order for human investigator attention). It does NOT imply guilt,
   criminality, legal culpability, or probability of crime.
2. HYPOTHESIS != EVIDENCE: Investigator notes, theories, and working hypotheses are
   human-authored thought records. The platform strictly prohibits treating notes as
   proven forensic evidence.
3. SOURCE IMMUTABILITY: Case creation, entity referencing, and case archiving/deletion
   never mutate, alter, or delete underlying Phase 3 authoritative evidence records or
   Phase 4–10 analytical outputs. Cascades are confined strictly to case subsystem tables.
4. CROSS-CASE RECURRENCE != CRIMINAL SYNDICATE: An entity appearing in multiple cases
   indicates operational co-occurrence across investigations, NEVER criminal association.
5. GROUND-TRUTH FIREWALL: Case management is isolated from synthetic benchmark scenarios.
"""

from datetime import datetime
from typing import Any, List, Optional
import uuid

from sqlalchemy import (
    BigInteger,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class InvestigationCaseModel(Base):
    """Case dossier representing an investigator's organized investigation."""

    __tablename__ = "investigation_cases"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_number: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="OPEN", index=True
    )  # OPEN, ON_HOLD, CLOSED, ARCHIVED
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="MEDIUM", index=True
    )  # CRITICAL, HIGH, MEDIUM, LOW (Workflow Urgency)
    tags: Mapped[List[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    created_by: Mapped[str] = mapped_column(
        String(100), nullable=False, default="investigator"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now(), index=True
    )
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    methodology_version: Mapped[str] = mapped_column(
        String(50), nullable=False, default="1.0.0"
    )

    # Relationships (Cascades restricted strictly to case subsystem tables)
    entities: Mapped[List["CaseEntityReferenceModel"]] = relationship(
        "CaseEntityReferenceModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseEntityReferenceModel.added_at.desc()",
    )
    findings: Mapped[List["CaseFindingReferenceModel"]] = relationship(
        "CaseFindingReferenceModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseFindingReferenceModel.added_at.desc()",
    )
    evidence_refs: Mapped[List["CaseEvidenceReferenceModel"]] = relationship(
        "CaseEvidenceReferenceModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseEvidenceReferenceModel.added_at.desc()",
    )
    notes: Mapped[List["CaseNoteModel"]] = relationship(
        "CaseNoteModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseNoteModel.created_at.desc()",
    )
    actions: Mapped[List["CaseActionModel"]] = relationship(
        "CaseActionModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseActionModel.created_at.desc()",
    )
    activity_events: Mapped[List["CaseActivityEventModel"]] = relationship(
        "CaseActivityEventModel",
        back_populates="case",
        cascade="all, delete-orphan",
        order_by="CaseActivityEventModel.created_at.desc()",
    )

    __table_args__ = (
        Index("ix_investigation_cases_status_updated", "status", "updated_at"),
    )


class CaseEntityReferenceModel(Base):
    """Reference linking an entity (IP, Transaction, Address) to a case."""

    __tablename__ = "case_entity_references"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    entity_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # IP, TRANSACTION, ADDRESS
    entity_id: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True
    )  # Canonical ID e.g. ip:192.0.2.1
    reference_role: Mapped[str] = mapped_column(
        String(50), nullable=False, default="SUPPORTING"
    )  # PRIMARY, SUPPORTING, CONTEXT, FOLLOW_UP
    investigator_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    added_by: Mapped[str] = mapped_column(String(100), nullable=False, default="investigator")
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="entities"
    )

    __table_args__ = (
        UniqueConstraint("case_id", "entity_type", "entity_id", name="uq_case_entity_ref"),
        Index("ix_case_entity_lookup", "entity_type", "entity_id"),
    )


class CaseFindingReferenceModel(Base):
    """Analytical finding attached to a case with a frozen methodology context."""

    __tablename__ = "case_finding_references"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    finding_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # PRIORITY_EVALUATION, ML_ANOMALY, TEMPORAL_FINDING, CORRELATION
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(128), nullable=False)
    investigative_priority: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    confidence_band: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    methodology_version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0.0")
    source_run_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    finding_summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_references: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    added_by: Mapped[str] = mapped_column(String(100), nullable=False, default="investigator")
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="findings"
    )

    __table_args__ = (
        UniqueConstraint("case_id", "finding_type", "source_id", name="uq_case_finding_ref"),
        Index("ix_case_finding_entity", "entity_type", "entity_id"),
    )


class CaseEvidenceReferenceModel(Base):
    """Reference linking an evidence item (observed or derived) to a case."""

    __tablename__ = "case_evidence_references"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    evidence_class: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # OBSERVED, DERIVED, INFERRED, HYPOTHESIZED
    evidence_source: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # NETWORK_OBSERVATION, BLOCKCHAIN_TRANSACTION, CORRELATION_RECORD
    source_record_id: Mapped[str] = mapped_column(String(128), nullable=False)
    evidence_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    provenance_ids: Mapped[Optional[List[int]]] = mapped_column(JSONB, nullable=True)
    added_by: Mapped[str] = mapped_column(String(100), nullable=False, default="investigator")
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="evidence_refs"
    )

    __table_args__ = (
        Index("ix_case_evidence_source", "evidence_source", "source_record_id"),
    )


class CaseNoteModel(Base):
    """Investigator-authored note, theory, or hypothesis."""

    __tablename__ = "case_notes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author: Mapped[str] = mapped_column(String(100), nullable=False, default="investigator")
    note_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="OBSERVATION", index=True
    )  # OBSERVATION, HYPOTHESIS, QUESTION, ACTION, DECISION
    text: Mapped[str] = mapped_column(Text, nullable=False)
    linked_entity_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    linked_entity_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    linked_finding_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now(), onupdate=func.now()
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="notes"
    )


class CaseActionModel(Base):
    """Action task for tracking investigative follow-up items."""

    __tablename__ = "case_actions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="TODO", index=True
    )  # TODO, IN_PROGRESS, DONE, CANCELLED
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="MEDIUM"
    )  # HIGH, MEDIUM, LOW
    assigned_to: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    linked_entity_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    linked_entity_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="actions"
    )


class CaseActivityEventModel(Base):
    """Immutable audit record of a workflow activity occurring in a case."""

    __tablename__ = "case_activity_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    case_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("investigation_cases.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # CASE_CREATED, STATUS_CHANGED, ENTITY_LINKED, ENTITY_UNLINKED, FINDING_ATTACHED, EVIDENCE_REFERENCED, NOTE_ADDED, ACTION_CREATED, ACTION_COMPLETED
    actor: Mapped[str] = mapped_column(String(100), nullable=False, default="investigator")
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    event_metadata: Mapped[Optional[Any]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=func.now()
    )

    case: Mapped["InvestigationCaseModel"] = relationship(
        "InvestigationCaseModel", back_populates="activity_events"
    )

    __table_args__ = (
        Index("ix_case_activity_chronological", "case_id", "created_at"),
    )
