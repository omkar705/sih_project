"""Pydantic schemas for Phase 8 AI/ML Engine API contracts.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.ml.models import MLEntityScope, MLModelFamily, MLRunStatus


MODEL_ID_PATTERN = r"^[a-zA-Z0-9_-]+$"
MODEL_VERSION_PATTERN = r"^[a-zA-Z0-9_-]+(\.[a-zA-Z0-9_-]+)*$"


class MLTrainingRequest(BaseModel):
    """Request schema for training an unsupervised anomaly model."""
    model_id: str = Field(
        ...,
        pattern=MODEL_ID_PATTERN,
        description="Unique model identifier (e.g. isoforest_address_v1, bitcoin-iforest)",
    )
    entity_scope: MLEntityScope = Field(..., description="Target entity scope: IP, TRANSACTION, or ADDRESS")
    model_family: MLModelFamily = Field(default=MLModelFamily.ISOLATION_FOREST)
    model_version: str = Field(
        default="1.0.0",
        pattern=MODEL_VERSION_PATTERN,
        description="Semantic model version (e.g. 1.0.0)",
    )
    feature_set_version: str = Field(
        default="1.0.0",
        pattern=MODEL_VERSION_PATTERN,
        description="Expected Phase 7 feature set version",
    )
    n_estimators: int = Field(default=100, ge=10, le=500, description="Number of trees in Isolation Forest")
    contamination: float = Field(default=0.05, gt=0.0, lt=0.5, description="Expected nominal contamination rate")
    random_state: int = Field(default=42, description="Random seed for deterministic reproducibility")
    feature_run_id: uuid.UUID | None = Field(default=None, description="Optional specific Phase 7 feature run to train on")


class MLTrainingResponse(BaseModel):
    """Response schema for model training execution."""
    model_id: str
    model_version: str
    entity_scope: str
    training_run_id: uuid.UUID
    status: MLRunStatus
    total_entities_trained: int
    raw_threshold: float
    normalized_threshold: float
    artifact_hash: str
    duration_ms: float | None = None
    error_message: str | None = None


class MLInferenceRequest(BaseModel):
    """Request schema for executing batch anomaly inference."""
    model_id: str = Field(
        ...,
        pattern=MODEL_ID_PATTERN,
        description="Model identifier to load and execute",
    )
    model_version: str = Field(
        default="1.0.0",
        pattern=MODEL_VERSION_PATTERN,
        description="Model version (e.g. 1.0.0)",
    )
    feature_run_id: uuid.UUID = Field(..., description="Phase 7 feature run to evaluate")


class MLInferenceResponse(BaseModel):
    """Response schema for batch inference execution."""
    inference_run_id: uuid.UUID
    model_id: str
    model_version: str
    feature_run_id: uuid.UUID
    status: MLRunStatus
    total_entities_evaluated: int
    total_anomalies_flagged: int
    applied_raw_threshold: float
    applied_normalized_threshold: float
    canonical_result_hash: str | None = None
    duration_ms: float | None = None
    error_message: str | None = None


class FeatureAttributionSchema(BaseModel):
    """Schema for individual feature attribution in original empirical units."""
    feature_name: str
    feature_value: Any
    baseline_median: float
    baseline_iqr: float
    deviation_metric: float
    heuristic_influence_score: float
    units: str
    description: str


class MLExplanationResponse(BaseModel):
    """Schema for post-hoc explanation of an anomalous entity."""
    attribution_method: str = "POST_HOC_MARGINAL_DEVIATION_HEURISTIC"
    top_contributing_features: list[FeatureAttributionSchema]
    explanation_text: str


class MLAnomalyResultResponse(BaseModel):
    """Response schema for an analytical anomaly result."""
    id: uuid.UUID
    inference_run_id: uuid.UUID
    feature_record_id: uuid.UUID
    entity_type: str
    entity_id: str
    raw_anomaly_score: float
    normalized_anomaly_score: float
    anomaly_rank: int
    is_anomaly: bool
    threshold_used: float
    model_version: str
    feature_set_version: str
    supporting_provenance_ids: list[int]
    deterministic_result_key: str
    created_at: datetime
    explanation: MLExplanationResponse | None = None
