"""SQLAlchemy models for Phase 7 Behavioral Feature Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Behavioral Representations, NOT Judicial Verdicts: Feature vectors represent
   deterministic empirical and derived measurements. They NEVER determine guilt,
   criminality, legal culpability, person identity, or wallet ownership.
2. MULTI_ENTITY is an analytical finding scope only. It is NEVER a feature entity,
   graph node, person, organization, or cluster.
3. Satoshi values remain exact integers using PostgreSQL BIGINT and Python integer
   arithmetic.
4. Closed Feature Registry: feature_values contains only approved features.
   Unknown keys are strictly rejected.
5. Multi-Run Coexistence: Unique constraint on (feature_run_id, entity_type, entity_id)
   ensures historical runs coexist without data collision or silent overwrites.
"""

from datetime import datetime
from typing import Any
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
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class BehavioralFeatureRunModel(Base):
    """Operational audit log of a Phase 7 feature-engineering run.

    Lifecycle:
        RUNNING -> SUCCESS | FAILED
    """

    __tablename__ = "behavioral_feature_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    feature_set_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    algorithm_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    input_scope: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    total_entities_processed: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_records_generated: Mapped[int] = mapped_column(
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

    # Relationship to run-scoped feature records
    records: Mapped[list["BehavioralFeatureRecordModel"]] = relationship(
        "BehavioralFeatureRecordModel",
        back_populates="run",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_behavioral_feature_runs_status", "status"),
        Index("ix_behavioral_feature_runs_started_at", "started_at"),
    )


class BehavioralFeatureRecordModel(Base):
    """Evidence-grounded behavioral feature vector persisted in PostgreSQL.

    Invariants:
    - Run-scoped uniqueness: UNIQUE (feature_run_id, entity_type, entity_id)
    - entity_type is strictly 'IP', 'TRANSACTION', or 'ADDRESS'.
    - deterministic_feature_key: SHA-256 over canonical entity feature document
    - Exact integer Satoshis in total_satoshis (BIGINT)
    - Closed feature registry validated before persistence
    - Multi-layer provenance retained in supporting_*_ids
    """

    __tablename__ = "behavioral_feature_records"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    feature_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("behavioral_feature_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    feature_set_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )

    # Typed core metrics for indexed querying & filtering
    activity_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_satoshis: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    graph_degree: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    temporal_burst_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    motif_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    correlation_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    # Complete deterministic feature vector dictionary
    feature_values: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False
    )

    # Type-specific multi-layer provenance references
    supporting_transaction_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_network_observation_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_unified_observation_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_address_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_correlation_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_temporal_finding_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    supporting_provenance_ids: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, default=list
    )

    deterministic_feature_key: Mapped[str] = mapped_column(
        CHAR(64), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship to operational run
    run: Mapped["BehavioralFeatureRunModel"] = relationship(
        "BehavioralFeatureRunModel", back_populates="records"
    )

    __table_args__ = (
        UniqueConstraint(
            "feature_run_id",
            "entity_type",
            "entity_id",
            name="uq_behavioral_feature_run_entity",
        ),
        Index("ix_behavioral_feature_records_run_id", "feature_run_id"),
        Index("ix_behavioral_feature_records_entity", "entity_type", "entity_id"),
        Index("ix_behavioral_feature_records_key", "deterministic_feature_key"),
    )
