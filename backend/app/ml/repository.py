"""Persistence repository for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.models.ml import (
    MLAnomalyResultModel,
    MLExplanationModel,
    MLInferenceRunModel,
    MLModel,
    MLTrainingRunModel,
)


class MLRepository:
    """PostgreSQL repository handling ML models, training runs, inference runs, and explanations."""

    def __init__(self, session: Session):
        self.session = session

    def get_model(self, model_id: str, model_version: str) -> MLModel | None:
        """Retrieve model metadata by model_id and model_version."""
        stmt = select(MLModel).where(
            MLModel.model_id == model_id,
            MLModel.model_version == model_version,
        )
        return self.session.execute(stmt).scalar_one_or_none()

    def get_model_by_id(self, model_uuid: uuid.UUID) -> MLModel | None:
        """Retrieve model metadata by primary key UUID."""
        stmt = select(MLModel).where(MLModel.id == model_uuid)
        return self.session.execute(stmt).scalar_one_or_none()

    def list_models(self, entity_scope: str | None = None) -> list[MLModel]:
        """List registered ML models, optionally filtered by entity scope."""
        stmt = select(MLModel)
        if entity_scope:
            stmt = stmt.where(MLModel.entity_scope == entity_scope)
        stmt = stmt.order_by(MLModel.created_at.desc())
        return list(self.session.execute(stmt).scalars().all())

    def get_training_run(self, run_id: uuid.UUID) -> MLTrainingRunModel | None:
        """Retrieve training run audit record by ID."""
        stmt = select(MLTrainingRunModel).where(MLTrainingRunModel.id == run_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_inference_run(self, run_id: uuid.UUID) -> MLInferenceRunModel | None:
        """Retrieve inference run audit record by ID."""
        stmt = select(MLInferenceRunModel).where(MLInferenceRunModel.id == run_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_ranked_anomalies(
        self,
        inference_run_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
        flagged_only: bool = False,
    ) -> list[MLAnomalyResultModel]:
        """Retrieve ranked anomaly results for an inference run.

        Strictly ordered by anomaly_rank ASC, entity_id ASC.
        """
        stmt = (
            select(MLAnomalyResultModel)
            .options(joinedload(MLAnomalyResultModel.explanation))
            .where(MLAnomalyResultModel.inference_run_id == inference_run_id)
        )
        if flagged_only:
            stmt = stmt.where(MLAnomalyResultModel.is_anomaly.is_(True))

        stmt = stmt.order_by(
            MLAnomalyResultModel.anomaly_rank.asc(),
            MLAnomalyResultModel.entity_id.asc(),
        ).limit(limit).offset(offset)

        return list(self.session.execute(stmt).scalars().all())

    def get_anomaly_explanation(
        self, anomaly_result_id: uuid.UUID
    ) -> MLExplanationModel | None:
        """Retrieve explanation for an anomaly result."""
        stmt = select(MLExplanationModel).where(
            MLExplanationModel.anomaly_result_id == anomaly_result_id
        )
        return self.session.execute(stmt).scalar_one_or_none()
