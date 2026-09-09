"""Model training service and artifact lifecycle for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Scope Isolation: IP, TRANSACTION, and ADDRESS models train independently in isolated spaces.
2. Frozen Thresholds: Operational thresholds (raw_threshold, normalized_threshold) are computed
   from the training baseline distribution and frozen in ml_models.training_summary.
3. Reproducibility: Pinned scikit-learn IsolationForest, deterministic random_state,
   and canonical hashing guarantee reproducible training runs.
4. Artifact Security: Model binaries are saved locally to /app/data/models/, SHA-256 hashed,
   and bound to immutable metadata.
"""

from datetime import datetime, timezone
import time
from typing import Any
import uuid

import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.feature import BehavioralFeatureRecordModel
from app.db.models.ml import MLModel, MLTrainingRunModel
from app.ml.matrix import FeatureMatrixBuilder
from app.ml.models import MLEntityScope, MLModelFamily, MLRunStatus
from app.ml.preprocessor import MLPreprocessor
from app.ml.schemas import MLTrainingRequest, MLTrainingResponse
from app.ml.security import cleanup_failed_artifact, get_model_artifact_path, save_model_artifact


class MLTrainingService:
    """Orchestrates model training, preprocessing fitting, artifact persistence, and audit logging."""

    def __init__(self, session: Session):
        self.session = session

    def train_model(self, request: MLTrainingRequest) -> MLTrainingResponse:
        """Execute model training pipeline under audit lifecycle."""
        training_run_id = uuid.uuid4()
        model_uuid = uuid.uuid4()
        start_time = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        # 1. Fetch feature records from PostgreSQL for the target entity scope
        query = select(BehavioralFeatureRecordModel).where(
            BehavioralFeatureRecordModel.entity_type == request.entity_scope.value
        )
        if request.feature_run_id is not None:
            query = query.where(
                BehavioralFeatureRecordModel.feature_run_id == request.feature_run_id
            )

        records = self.session.execute(query).scalars().all()

        artifact_path_str: str | None = None

        try:
            # 2. Build deterministic dual-domain matrix
            dual_matrix = FeatureMatrixBuilder.build_matrix(
                records=list(records), entity_scope=request.entity_scope
            )
            n_samples = len(dual_matrix.entity_ids)

            if n_samples == 0:
                raise ValueError(
                    f"No feature records found for entity scope '{request.entity_scope.value}' "
                    f"to train model '{request.model_id}'."
                )

            # 3. Fit preprocessing pipeline (median imputation, log1p, RobustScaler)
            preprocessor = MLPreprocessor(dual_matrix.feature_names)
            X_prep = preprocessor.fit_transform(dual_matrix.matrix)

            # 4. Train Isolation Forest
            max_samples = min(256, n_samples)
            iso_forest = IsolationForest(
                n_estimators=request.n_estimators,
                contamination=request.contamination,
                random_state=request.random_state,
                max_samples=max_samples,
                n_jobs=1,  # Single thread for deterministic reproducibility
            )
            iso_forest.fit(X_prep)

            # 5. Compute baseline scoring metrics and frozen thresholds
            raw_scores = iso_forest.decision_function(X_prep)
            s_min = float(np.min(raw_scores))
            s_max = float(np.max(raw_scores))
            s_span = (s_max - s_min) if (s_max - s_min) > 1e-12 else 1.0

            # Raw threshold: percentile matching nominal contamination
            raw_threshold = float(np.percentile(raw_scores, request.contamination * 100.0))

            # Normalized threshold [0.0 - 100.0]
            normalized_threshold = float(
                np.clip(100.0 * ((s_max - raw_threshold) / s_span), 0.0, 100.0)
            )

            # Baseline percentiles
            p50 = float(np.percentile(raw_scores, 50.0))
            p75 = float(np.percentile(raw_scores, 75.0))
            p90 = float(np.percentile(raw_scores, 90.0))
            p95 = float(np.percentile(raw_scores, 95.0))
            p99 = float(np.percentile(raw_scores, 99.0))

            # Feature baseline stats in original empirical units for explainability
            feature_baseline_stats = {}
            for col_idx, fname in enumerate(dual_matrix.feature_names):
                col_vals = dual_matrix.matrix[:, col_idx]
                valid_mask = ~np.isnan(col_vals)
                if np.any(valid_mask):
                    v_med = float(np.median(col_vals[valid_mask]))
                    v_q75, v_q25 = np.percentile(col_vals[valid_mask], [75, 25])
                    v_iqr = float(v_q75 - v_q25)
                else:
                    v_med = 0.0
                    v_iqr = 0.0
                feature_baseline_stats[fname] = {"median": v_med, "iqr": v_iqr}

            training_summary = {
                "raw_threshold": raw_threshold,
                "normalized_threshold": normalized_threshold,
                "raw_score_min": s_min,
                "raw_score_max": s_max,
                "baseline_percentiles": {
                    "p50": p50,
                    "p75": p75,
                    "p90": p90,
                    "p95": p95,
                    "p99": p99,
                },
                "feature_baseline_stats": feature_baseline_stats,
            }

            # 6. Bundle model payload and persist artifact with SHA-256 hash
            artifact_payload = {
                "model": iso_forest,
                "preprocessor_config": preprocessor.get_config(),
                "feature_names": dual_matrix.feature_names,
                "entity_scope": request.entity_scope.value,
                "training_summary": training_summary,
            }

            artifact_path_str, artifact_hash = save_model_artifact(
                artifact_payload, request.model_id, request.model_version
            )

            # 7. Persist MLModel record
            model_record = MLModel(
                id=model_uuid,
                model_id=request.model_id,
                model_family=request.model_family.value,
                model_version=request.model_version,
                algorithm_version="1.0.0",
                entity_scope=request.entity_scope.value,
                feature_set_version=request.feature_set_version,
                feature_names=dual_matrix.feature_names,
                hyperparameters={
                    "n_estimators": request.n_estimators,
                    "contamination": request.contamination,
                    "random_state": request.random_state,
                    "max_samples": max_samples,
                },
                preprocessing_config=preprocessor.get_config(),
                training_input_scope={
                    "feature_run_id": str(request.feature_run_id) if request.feature_run_id else None,
                    "entity_scope": request.entity_scope.value,
                    "total_records": n_samples,
                },
                training_dataset_hash=dual_matrix.matrix_hash,
                artifact_hash=artifact_hash,
                artifact_path=artifact_path_str,
                library_versions={"scikit-learn": "1.6.1", "numpy": "2.2.2"},
                training_summary=training_summary,
            )
            self.session.add(model_record)

            # 8. Persist MLTrainingRunModel record (SUCCESS)
            duration_ms = round((time.perf_counter() - t0) * 1000, 2)
            run_record = MLTrainingRunModel(
                id=training_run_id,
                model_id=model_uuid,
                started_at=start_time,
                completed_at=datetime.now(timezone.utc),
                duration_ms=duration_ms,
                status=MLRunStatus.SUCCESS.value,
                total_entities_trained=n_samples,
                training_metrics={
                    "score_mean": float(np.mean(raw_scores)),
                    "score_std": float(np.std(raw_scores)),
                    "raw_threshold": raw_threshold,
                    "normalized_threshold": normalized_threshold,
                },
            )
            self.session.add(run_record)
            self.session.commit()

            return MLTrainingResponse(
                model_id=request.model_id,
                model_version=request.model_version,
                entity_scope=request.entity_scope.value,
                training_run_id=training_run_id,
                status=MLRunStatus.SUCCESS,
                total_entities_trained=n_samples,
                raw_threshold=raw_threshold,
                normalized_threshold=normalized_threshold,
                artifact_hash=artifact_hash,
                duration_ms=duration_ms,
            )

        except Exception as e:
            self.session.rollback()
            if artifact_path_str:
                cleanup_failed_artifact(artifact_path_str)

            # Attempt to record failure audit log if model_uuid was generated
            duration_ms = round((time.perf_counter() - t0) * 1000, 2)
            try:
                # If model_record was not saved, we do not have a foreign key to ml_models,
                # so we can log to python logger or rollback cleanly
                pass
            except Exception:
                pass

            raise e
