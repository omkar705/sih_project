"""SQLAlchemy models for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. ANOMALY != CRIME: ML results represent unsupervised analytical deviations.
   They NEVER determine guilt, criminality, legal culpability, identity attribution,
   wallet ownership, or final investigative priority.
2. Model Immutability: Every model configuration is versioned. Changing hyperparameters,
   features, or preprocessing requires a new model version.
3. Multi-Run Coexistence: Unique constraint on (inference_run_id, entity_type, entity_id)
   ensures historical inference runs coexist cleanly without silent overwrites.
4. Frozen Thresholds: Operational thresholds are stored in ml_models.training_summary
   and frozen during training. Inference loads and applies the frozen threshold without
   adapting to batch composition.
5. Deterministic Ranking: Ordered strictly by raw_anomaly_score ASC, entity_id ASC.
6. Post-Hoc Heuristic Explanations: Explanations are explicitly labeled as an analytical
   heuristic and expose values in original empirical units.
7. Multi-Layer Provenance: Every anomaly result retains supporting_provenance_ids.
"""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import (
    BigInteger,
    Boolean,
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


class MLModel(Base):
    """Immutable metadata and versioning record for trained ML anomaly models."""

    __tablename__ = "ml_models"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_id: Mapped[str] = mapped_column(String(50), nullable=False)
    model_family: Mapped[str] = mapped_column(
        String(50), default="ISOLATION_FOREST", nullable=False
    )
    model_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    algorithm_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    entity_scope: Mapped[str] = mapped_column(String(20), nullable=False)
    feature_set_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    feature_names: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    hyperparameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    preprocessing_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    training_input_scope: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    training_dataset_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    artifact_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False)
    library_versions: Mapped[dict[str, str]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    training_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    training_runs: Mapped[list["MLTrainingRunModel"]] = relationship(
        "MLTrainingRunModel", back_populates="model", cascade="all, delete-orphan"
    )
    inference_runs: Mapped[list["MLInferenceRunModel"]] = relationship(
        "MLInferenceRunModel", back_populates="model"
    )

    __table_args__ = (
        UniqueConstraint("model_id", "model_version", name="uq_ml_model_id_version"),
        Index("ix_ml_models_entity_scope", "entity_scope"),
        Index("ix_ml_models_family", "model_family"),
    )


class MLTrainingRunModel(Base):
    """Operational audit log of an ML model training execution."""

    __tablename__ = "ml_training_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ml_models.id", ondelete="CASCADE"),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="RUNNING", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_entities_trained: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    training_metrics: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship
    model: Mapped["MLModel"] = relationship(
        "MLModel", back_populates="training_runs"
    )

    __table_args__ = (
        Index("ix_ml_training_runs_status", "status"),
        Index("ix_ml_training_runs_started_at", "started_at"),
    )


class MLInferenceRunModel(Base):
    """Operational audit log of a batch ML inference execution."""

    __tablename__ = "ml_inference_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ml_models.id", ondelete="RESTRICT"),
        nullable=False,
    )
    feature_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("behavioral_feature_runs.id", ondelete="RESTRICT"),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="RUNNING", nullable=False
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_entities_evaluated: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    total_anomalies_flagged: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    parameters: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    canonical_result_hash: Mapped[str | None] = mapped_column(
        CHAR(64), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    model: Mapped["MLModel"] = relationship(
        "MLModel", back_populates="inference_runs"
    )
    results: Mapped[list["MLAnomalyResultModel"]] = relationship(
        "MLAnomalyResultModel",
        back_populates="inference_run",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_ml_inference_runs_status", "status"),
        Index("ix_ml_inference_runs_model_id", "model_id"),
        Index("ix_ml_inference_runs_feature_run_id", "feature_run_id"),
        Index("ix_ml_inference_runs_started_at", "started_at"),
    )


class MLAnomalyResultModel(Base):
    """Entity-level analytical anomaly output generated by ML inference."""

    __tablename__ = "ml_anomaly_results"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    inference_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ml_inference_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    feature_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("behavioral_feature_records.id", ondelete="RESTRICT"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    raw_anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    normalized_anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    anomaly_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    threshold_used: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(20), nullable=False)
    feature_set_version: Mapped[str] = mapped_column(String(20), nullable=False)
    supporting_provenance_ids: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    deterministic_result_key: Mapped[str] = mapped_column(
        CHAR(64), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    inference_run: Mapped["MLInferenceRunModel"] = relationship(
        "MLInferenceRunModel", back_populates="results"
    )
    explanation: Mapped["MLExplanationModel | None"] = relationship(
        "MLExplanationModel",
        back_populates="anomaly_result",
        uselist=False,
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "inference_run_id",
            "entity_type",
            "entity_id",
            name="uq_ml_anomaly_run_entity",
        ),
        Index("ix_ml_anomaly_results_run_id", "inference_run_id"),
        Index("ix_ml_anomaly_results_entity", "entity_type", "entity_id"),
        Index("ix_ml_anomaly_results_rank", "inference_run_id", "anomaly_rank"),
        Index("ix_ml_anomaly_results_flagged", "inference_run_id", "is_anomaly"),
        Index("ix_ml_anomaly_results_key", "deterministic_result_key"),
    )


class MLExplanationModel(Base):
    """Feature-level post-hoc heuristic explanation for an anomalous entity."""

    __tablename__ = "ml_explanations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    anomaly_result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("ml_anomaly_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    attribution_method: Mapped[str] = mapped_column(
        String(50), default="POST_HOC_MARGINAL_DEVIATION_HEURISTIC", nullable=False
    )
    top_contributing_features: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    explanation_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship
    anomaly_result: Mapped["MLAnomalyResultModel"] = relationship(
        "MLAnomalyResultModel", back_populates="explanation"
    )

    __table_args__ = (
        UniqueConstraint(
            "anomaly_result_id", name="uq_ml_explanation_anomaly_result"
        ),
        Index("ix_ml_explanations_entity", "entity_type", "entity_id"),
    )
