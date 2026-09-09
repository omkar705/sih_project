"""SQLAlchemy models for evidence files, ingestion runs, provenance, quarantine, and conflicts.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

NOTE: In strict compliance with scientific isolation principles, these models contain zero
ground-truth simulation labels (scenario_id, behavioral_label, rationale).
"""

import uuid
from sqlalchemy import (
    BigInteger,
    Boolean,
    CHAR,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.db.base import Base


class EvidenceFileModel(Base):
    """Immutable catalog of source evidence files ingested by the platform."""

    __tablename__ = "evidence_files"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sha256_hash: Mapped[str] = mapped_column(CHAR(64), unique=True, nullable=False, index=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("file_size_bytes >= 0", name="ck_evidence_files_size"),
        nullable=False,
    )
    format: Mapped[str] = mapped_column(String(20), nullable=False)
    first_ingested_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    runs = relationship("IngestionRunModel", back_populates="evidence_file")


class IngestionRunModel(Base):
    """Audit log of an execution run ingesting a source evidence file."""

    __tablename__ = "ingestion_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evidence_file_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("evidence_files.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    detected_schema: Mapped[str] = mapped_column(String(50), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    parser_version: Mapped[str] = mapped_column(String(20), default="1.0.0", nullable=False)
    started_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_ms: Mapped[float] = mapped_column(
        Numeric(10, 2),
        CheckConstraint("duration_ms >= 0.0", name="ck_ingestion_runs_duration"),
        nullable=False,
    )
    total_records: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("total_records >= 0", name="ck_ingestion_runs_total"),
        nullable=False,
    )
    valid_records: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("valid_records >= 0", name="ck_ingestion_runs_valid"),
        nullable=False,
    )
    quarantined_records: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("quarantined_records >= 0", name="ck_ingestion_runs_quarantined"),
        nullable=False,
    )
    duplicate_records: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("duplicate_records >= 0", name="ck_ingestion_runs_duplicate"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)  # SUCCESS, PARTIAL_SUCCESS, FAILED
    canonical_dataset_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    validation_summary: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    # Relationships
    evidence_file = relationship("EvidenceFileModel", back_populates="runs")
    provenance_records = relationship(
        "RecordProvenanceModel", back_populates="ingestion_run", passive_deletes=True
    )
    quarantine_items = relationship(
        "QuarantinedRecordModel", back_populates="ingestion_run", passive_deletes=True
    )


class RecordProvenanceModel(Base):
    """Forensic audit link connecting persisted entities to evidence files and lines."""

    __tablename__ = "record_provenance"
    __table_args__ = (
        UniqueConstraint(
            "ingestion_run_id",
            "source_record_index",
            "entity_type",
            "entity_id",
            name="uq_record_provenance",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    evidence_file_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("evidence_files.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    ingestion_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_runs.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    source_record_index: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("source_record_index >= 1", name="ck_provenance_record_index"),
        nullable=False,
    )
    source_record_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    canonical_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    evidence_file = relationship("EvidenceFileModel")
    ingestion_run = relationship("IngestionRunModel", back_populates="provenance_records")


class QuarantinedRecordModel(Base):
    """Immutable forensic rejection log storing unparseable or schema-violating evidence records.
    
    Protected with ON DELETE RESTRICT on ingestion_run_id and evidence_file_id to prevent
    casual destruction of forensic audit records.
    """

    __tablename__ = "quarantined_records"

    quarantine_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    evidence_file_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("evidence_files.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    ingestion_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ingestion_runs.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    source_record_index: Mapped[int | None] = mapped_column(
        Integer,
        CheckConstraint("source_record_index >= 1", name="ck_quarantine_record_index"),
        nullable=True,
    )
    source_record_identifier: Mapped[str | None] = mapped_column(String(100), nullable=True)
    validation_category: Mapped[str] = mapped_column(String(30), nullable=False)
    error_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    raw_record_snippet: Mapped[str] = mapped_column(String(512), nullable=False)
    is_fatal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quarantined_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    evidence_file = relationship("EvidenceFileModel")
    ingestion_run = relationship("IngestionRunModel", back_populates="quarantine_items")


class EvidenceConflictModel(Base):
    """Forensic record of detected identity collisions sharing the same natural key
    but containing materially conflicting canonical content.
    """

    __tablename__ = "evidence_conflicts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    existing_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    conflicting_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    existing_evidence_file_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("evidence_files.id", ondelete="RESTRICT"), nullable=True
    )
    conflicting_evidence_file_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("evidence_files.id", ondelete="RESTRICT"), nullable=True
    )
    conflicting_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ingestion_runs.id", ondelete="RESTRICT"), nullable=True
    )
    conflicting_raw_snippet: Mapped[str] = mapped_column(String(512), nullable=False)
    conflict_reason: Mapped[str] = mapped_column(Text, nullable=False)
    detected_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
