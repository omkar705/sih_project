"""Phase 8 AI/ML Engine package.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. ANOMALY != CRIME: Model outputs represent statistical deviations from baseline behavior.
   They NEVER determine guilt, criminality, legal culpability, identity attribution,
   wallet ownership, or final investigative priority.
2. Authoritative Input: Strictly consumes Phase 7 behavioral_feature_records and FeatureRegistry.
3. Ranking Determinism: Ordered strictly by raw_anomaly_score ASC, entity_id ASC.
4. Frozen Thresholds: Operational thresholds are frozen during training and never recomputed
   on inference batches.
5. Post-Hoc Heuristic Explanations: Explanations are explicitly labeled as an analytical
   heuristic and expose values in original empirical units (Satoshis, seconds, counts, ratios).
"""

from app.ml.canonical import (
    compute_canonical_inference_result_hash,
    compute_deterministic_ml_result_key,
    compute_model_config_hash,
)
from app.ml.explanation import MLExplanationService
from app.ml.inference import MLInferenceService
from app.ml.matrix import DualDomainFeatureMatrix, FeatureMatrixBuilder
from app.ml.models import (
    AttributionMethod,
    FeatureAttribution,
    MLAnomalyResult,
    MLEntityScope,
    MLExplanation,
    MLModelFamily,
    MLRunStatus,
)
from app.ml.preprocessor import MLPreprocessor
from app.ml.repository import MLRepository
from app.ml.schemas import (
    FeatureAttributionSchema,
    MLAnomalyResultResponse,
    MLExplanationResponse,
    MLInferenceRequest,
    MLInferenceResponse,
    MLTrainingRequest,
    MLTrainingResponse,
)
from app.ml.security import (
    SecurityError,
    cleanup_failed_artifact,
    compute_file_sha256,
    get_model_artifact_path,
    get_models_dir,
    load_model_artifact,
    save_model_artifact,
)
from app.ml.service import MLService
from app.ml.training import MLTrainingService

__all__ = [
    "AttributionMethod",
    "DualDomainFeatureMatrix",
    "FeatureAttribution",
    "FeatureAttributionSchema",
    "FeatureMatrixBuilder",
    "MLAnomalyResult",
    "MLAnomalyResultResponse",
    "MLEntityScope",
    "MLExplanation",
    "MLExplanationResponse",
    "MLExplanationService",
    "MLInferenceRequest",
    "MLInferenceResponse",
    "MLInferenceService",
    "MLModelFamily",
    "MLPreprocessor",
    "MLRepository",
    "MLRunStatus",
    "MLService",
    "MLTrainingRequest",
    "MLTrainingResponse",
    "MLTrainingService",
    "SecurityError",
    "cleanup_failed_artifact",
    "compute_canonical_inference_result_hash",
    "compute_deterministic_ml_result_key",
    "compute_file_sha256",
    "compute_model_config_hash",
    "get_model_artifact_path",
    "get_models_dir",
    "load_model_artifact",
    "save_model_artifact",
]
