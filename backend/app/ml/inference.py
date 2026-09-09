"""Batch ML inference service, deterministic ranking, and frozen thresholding for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Deterministic Anomaly Ranking:
   - Ordered strictly by raw_anomaly_score ASC, entity_id ASC.
   - Preserves rank differentiation even when normalized scores saturate at 100.0.
2. Frozen Threshold Governance:
   - Inference strictly applies the frozen threshold stored in ml_models.training_summary.
   - Never recalculates thresholds based on inference batch composition.
3. Multi-Run Coexistence:
   - Unique constraint on (inference_run_id, entity_type, entity_id) guarantees historical
     runs coexist without collision or silent overwrites.
4. Artifact Security:
   - Verifies SHA-256 hash before deserializing model binary.
"""

from datetime import datetime, timezone
import time
from typing import Any
import uuid

import numpy as np
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.feature import BehavioralFeatureRecordModel
from app.db.models.ml import (
    MLAnomalyResultModel,
    MLExplanationModel,
    MLInferenceRunModel,
    MLModel,
)
from app.ml.canonical import (
    compute_canonical_inference_result_hash,
    compute_deterministic_ml_result_key,
)
from app.ml.explanation import MLExplanationService
from app.ml.matrix import FeatureMatrixBuilder
from app.ml.models import MLAnomalyResult, MLEntityScope, MLRunStatus
from app.ml.preprocessor import MLPreprocessor
from app.ml.schemas import MLInferenceRequest, MLInferenceResponse
from app.ml.security import load_model_artifact


class MLInferenceService:
    """Orchestrates model loading, batch anomaly scoring, ranking, and explanation persistence."""

    def __init__(self, session: Session):
        self.session = session

    def run_inference(self, request: MLInferenceRequest) -> MLInferenceResponse:
        """Execute batch inference pipeline under audit lifecycle."""
        inference_run_id = uuid.uuid4()
        start_time = datetime.now(timezone.utc)
        t0 = time.perf_counter()

        # 1. Fetch Model Metadata
        model_query = select(MLModel).where(
            MLModel.model_id == request.model_id,
            MLModel.model_version == request.model_version,
        )
        model_record = self.session.execute(model_query).scalar_one_or_none()
        if not model_record:
            raise ValueError(
                f"Model '{request.model_id}' version '{request.model_version}' not found."
            )

        entity_scope = MLEntityScope(model_record.entity_scope)

        # 2. Verify and Load Model Artifact
        payload = load_model_artifact(
            model_record.artifact_path, model_record.artifact_hash
        )
        iso_forest = payload["model"]
        preprocessor_config = payload["preprocessor_config"]
        feature_names = payload["feature_names"]
        training_summary = payload.get("training_summary", model_record.training_summary)

        preprocessor = MLPreprocessor.from_config(preprocessor_config, feature_names)

        # 3. Fetch Feature Records for this Feature Run
        feature_query = select(BehavioralFeatureRecordModel).where(
            BehavioralFeatureRecordModel.feature_run_id == request.feature_run_id,
            BehavioralFeatureRecordModel.entity_type == entity_scope.value,
        )
        records = self.session.execute(feature_query).scalars().all()
        n_records = len(records)

        if n_records == 0:
            # Record successful empty inference run
            run_record = MLInferenceRunModel(
                id=inference_run_id,
                model_id=model_record.id,
                feature_run_id=request.feature_run_id,
                started_at=start_time,
                completed_at=datetime.now(timezone.utc),
                duration_ms=0.0,
                status=MLRunStatus.SUCCESS.value,
                total_entities_evaluated=0,
                total_anomalies_flagged=0,
                parameters={"threshold_source": "FROZEN_MODEL_METADATA"},
                canonical_result_hash=None,
            )
            self.session.add(run_record)
            self.session.commit()

            return MLInferenceResponse(
                inference_run_id=inference_run_id,
                model_id=request.model_id,
                model_version=request.model_version,
                feature_run_id=request.feature_run_id,
                status=MLRunStatus.SUCCESS,
                total_entities_evaluated=0,
                total_anomalies_flagged=0,
                applied_raw_threshold=float(training_summary.get("raw_threshold", 0.0)),
                applied_normalized_threshold=float(training_summary.get("normalized_threshold", 80.0)),
                duration_ms=0.0,
            )

        # 4. Build Dual-Domain Matrix
        dual_matrix = FeatureMatrixBuilder.build_matrix(
            records=list(records), entity_scope=entity_scope
        )

        # 5. Preprocess Matrix using Frozen Parameters
        X_prep = preprocessor.transform(dual_matrix.matrix)

        # 6. Compute Raw Anomaly Scores (Isolation Forest decision function)
        # In Isolation Forest: lower raw score = more anomalous
        raw_scores = iso_forest.decision_function(X_prep)

        # 7. Normalize Scores Monotonically to [0.0 - 100.0]
        # Uses baseline min/max from training summary for stable cross-run normalization
        s_base_min = float(training_summary.get("raw_score_min", np.min(raw_scores)))
        s_base_max = float(training_summary.get("raw_score_max", np.max(raw_scores)))
        s_span = (s_base_max - s_base_min) if (s_base_max - s_base_min) > 1e-12 else 1.0

        normalized_scores = np.clip(
            100.0 * ((s_base_max - raw_scores) / s_span), 0.0, 100.0
        )

        # 8. Deterministic Ranking: Strictly ORDER BY raw_anomaly_score ASC, entity_id ASC
        # Lower raw score is more anomalous (rank 1)
        sort_keys = [
            (float(raw_scores[i]), str(dual_matrix.entity_ids[i]), i)
            for i in range(len(dual_matrix.entity_ids))
        ]
        sort_keys.sort(key=lambda item: (item[0], item[1]))

        ranks = np.zeros(len(dual_matrix.entity_ids), dtype=int)
        for rank_1_based, (_, _, orig_idx) in enumerate(sort_keys, 1):
            ranks[orig_idx] = rank_1_based

        # 9. Apply Frozen Threshold (NEVER recomputed from inference batch)
        frozen_raw_threshold = float(training_summary["raw_threshold"])
        frozen_norm_threshold = float(training_summary["normalized_threshold"])

        is_anomaly_flags = raw_scores <= frozen_raw_threshold
        total_flagged = int(np.sum(is_anomaly_flags))

        # 10. Generate Explanations & Anomaly Result Objects
        feature_baseline_stats = training_summary.get("feature_baseline_stats", {})
        results: list[MLAnomalyResult] = []
        db_results: list[MLAnomalyResultModel] = []
        db_explanations: list[MLExplanationModel] = []

        for i, eid in enumerate(dual_matrix.entity_ids):
            r_id = uuid.uuid4()
            raw_s = float(raw_scores[i])
            norm_s = float(normalized_scores[i])
            rank_val = int(ranks[i])
            flagged = bool(is_anomaly_flags[i])
            prov_ids = dual_matrix.provenance_map.get(eid, [])
            rec_id = dual_matrix.record_ids[i]

            result_key = compute_deterministic_ml_result_key(
                entity_type=entity_scope.value,
                entity_id=eid,
                feature_record_id=str(rec_id),
                feature_set_version=model_record.feature_set_version,
                model_id=request.model_id,
                model_version=request.model_version,
                raw_anomaly_score=raw_s,
                normalized_anomaly_score=norm_s,
                is_anomaly=flagged,
                threshold_used=frozen_raw_threshold,
                supporting_provenance_ids=prov_ids,
            )

            res_obj = MLAnomalyResult(
                id=r_id,
                inference_run_id=inference_run_id,
                feature_record_id=rec_id,
                entity_type=entity_scope.value,
                entity_id=eid,
                raw_anomaly_score=raw_s,
                normalized_anomaly_score=norm_s,
                anomaly_rank=rank_val,
                is_anomaly=flagged,
                threshold_used=frozen_raw_threshold,
                model_version=request.model_version,
                feature_set_version=model_record.feature_set_version,
                supporting_provenance_ids=prov_ids,
                deterministic_result_key=result_key,
            )

            # Generate post-hoc explanation in raw empirical units for flagged entities
            explanation_obj = None
            if flagged or rank_val <= 10:
                explanation_obj = MLExplanationService.explain_entity(
                    iso_forest=iso_forest,
                    preprocessor=preprocessor,
                    entity_id=eid,
                    entity_scope=entity_scope,
                    raw_feature_dict=dual_matrix.raw_feature_store[i],
                    feature_baseline_stats=feature_baseline_stats,
                    raw_score=raw_s,
                    normalized_score=norm_s,
                    anomaly_rank=rank_val,
                )
                explanation_obj.anomaly_result_id = r_id
                res_obj.explanation = explanation_obj

            results.append(res_obj)

            # Database model mapping
            db_res = MLAnomalyResultModel(
                id=r_id,
                inference_run_id=inference_run_id,
                feature_record_id=rec_id,
                entity_type=entity_scope.value,
                entity_id=eid,
                raw_anomaly_score=raw_s,
                normalized_anomaly_score=norm_s,
                anomaly_rank=rank_val,
                is_anomaly=flagged,
                threshold_used=frozen_raw_threshold,
                model_version=request.model_version,
                feature_set_version=model_record.feature_set_version,
                supporting_provenance_ids=prov_ids,
                deterministic_result_key=result_key,
            )
            db_results.append(db_res)

            if explanation_obj:
                db_exp = MLExplanationModel(
                    id=explanation_obj.id,
                    anomaly_result_id=r_id,
                    entity_type=entity_scope.value,
                    entity_id=eid,
                    attribution_method=explanation_obj.attribution_method,
                    top_contributing_features=explanation_obj.top_contributing_features,
                    explanation_text=explanation_obj.explanation_text,
                )
                db_explanations.append(db_exp)

        # 11. Compute Canonical Inference Result Hash
        inference_params = {
            "applied_raw_threshold": frozen_raw_threshold,
            "applied_normalized_threshold": frozen_norm_threshold,
            "threshold_source": "FROZEN_MODEL_METADATA",
            "model_id": request.model_id,
            "model_version": request.model_version,
        }
        canonical_result_hash = compute_canonical_inference_result_hash(
            model_id=request.model_id,
            model_version=request.model_version,
            feature_run_id=str(request.feature_run_id),
            parameters=inference_params,
            results=results,
        )

        # 12. Persist Inference Run, Anomaly Results, and Explanations
        duration_ms = round((time.perf_counter() - t0) * 1000, 2)
        run_record = MLInferenceRunModel(
            id=inference_run_id,
            model_id=model_record.id,
            feature_run_id=request.feature_run_id,
            started_at=start_time,
            completed_at=datetime.now(timezone.utc),
            duration_ms=duration_ms,
            status=MLRunStatus.SUCCESS.value,
            total_entities_evaluated=len(results),
            total_anomalies_flagged=total_flagged,
            parameters=inference_params,
            canonical_result_hash=canonical_result_hash,
        )

        self.session.add(run_record)
        self.session.add_all(db_results)
        self.session.add_all(db_explanations)
        self.session.commit()

        return MLInferenceResponse(
            inference_run_id=inference_run_id,
            model_id=request.model_id,
            model_version=request.model_version,
            feature_run_id=request.feature_run_id,
            status=MLRunStatus.SUCCESS,
            total_entities_evaluated=len(results),
            total_anomalies_flagged=total_flagged,
            applied_raw_threshold=frozen_raw_threshold,
            applied_normalized_threshold=frozen_norm_threshold,
            canonical_result_hash=canonical_result_hash,
            duration_ms=duration_ms,
        )
