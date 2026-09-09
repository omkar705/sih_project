"""Top-level ML Engine service facade for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
from sqlalchemy.orm import Session

from app.db.models.ml import MLAnomalyResultModel, MLModel
from app.ml.inference import MLInferenceService
from app.ml.models import MLEntityScope
from app.ml.repository import MLRepository
from app.ml.schemas import (
    MLInferenceRequest,
    MLInferenceResponse,
    MLTrainingRequest,
    MLTrainingResponse,
)
from app.ml.training import MLTrainingService


class MLService:
    """Unified service orchestrator for Phase 8 AI/ML Engine."""

    def __init__(self, session: Session):
        self.session = session
        self.repo = MLRepository(session)
        self.training_service = MLTrainingService(session)
        self.inference_service = MLInferenceService(session)

    def train_model(self, request: MLTrainingRequest) -> MLTrainingResponse:
        """Train and register a versioned unsupervised anomaly model."""
        return self.training_service.train_model(request)

    def run_inference(self, request: MLInferenceRequest) -> MLInferenceResponse:
        """Execute batch inference and record ranked anomaly results with explanations."""
        return self.inference_service.run_inference(request)

    def get_ranked_anomalies(
        self,
        inference_run_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
        flagged_only: bool = False,
    ) -> list[MLAnomalyResultModel]:
        """Query deterministically ranked anomaly alerts for investigative review."""
        return self.repo.get_ranked_anomalies(
            inference_run_id=inference_run_id,
            limit=limit,
            offset=offset,
            flagged_only=flagged_only,
        )

    def get_model(self, model_id: str, model_version: str) -> MLModel | None:
        """Retrieve model metadata."""
        return self.repo.get_model(model_id, model_version)

    def list_models(self, entity_scope: MLEntityScope | None = None) -> list[MLModel]:
        """List registered ML models."""
        scope_str = entity_scope.value if entity_scope else None
        return self.repo.list_models(entity_scope=scope_str)
