"""Deterministic sequential pipeline orchestrator for Phase 12.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Coordinates Stages 1 to 8:
RAW DATA -> Phase 2 Ingestion -> Phase 3 Persistence -> Phase 4 Correlation
         -> Phase 5 Graph -> Phase 6 Temporal -> Phase 7 Features -> Phase 8 ML
         -> Phase 9 Intelligence.

Maintains strict failure containment, immutable prior evidence, and reproducible run manifests.
"""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional
import uuid

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.correlation.schemas import CorrelationRunRequest
from app.correlation.service import CorrelationEngineService
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.db.session import get_session_factory
from app.feature.schemas import FeatureExtractionRequest
from app.feature.service import BehavioralFeatureService
from app.graph.schemas import GraphBuildRequest
from app.graph.service import EvidenceGraphService
from app.ingestion.config import DEFAULT_INGESTION_CONFIG
from app.ingestion.orchestrator import IngestionPipeline, IngestionResult
from app.intelligence.service import InvestigativeIntelligenceService
from app.ml.models import MLEntityScope
from app.ml.schemas import MLInferenceRequest, MLTrainingRequest
from app.ml.service import MLService
from app.pipeline.contracts import (
    PipelineRunManifest,
    PipelineStatus,
    StageContract,
    StageName,
    StageStatus,
)
from app.temporal.schemas import TemporalAnalysisRequest
from app.temporal.service import TemporalIntelligenceService

logger = get_logger("pipeline_orchestrator")


class PipelineOrchestrator:
    """Orchestrator executing the complete multi-stage analytical pipeline."""

    def __init__(
        self,
        session_factory: Optional[Callable[[], Session]] = None,
        manifest_dir: str = "data/evaluation/manifests",
    ):
        self.session_factory = session_factory or get_session_factory()
        self.manifest_dir = manifest_dir
        os.makedirs(self.manifest_dir, exist_ok=True)

    def run_pipeline(
        self,
        input_files: List[str | Path],
        dataset_name: str = "synthetic_dataset",
        seed: Optional[int] = 42,
        ml_entity_scope: MLEntityScope = MLEntityScope.TRANSACTION,
    ) -> PipelineRunManifest:
        """Execute all 8 operational stages in strict DAG order."""
        start_time = datetime.now(timezone.utc)
        pipeline_run_id = str(uuid.uuid4())

        # Compute dataset hash over raw files
        dataset_hash = self._compute_dataset_hash(input_files)

        manifest = PipelineRunManifest(
            pipeline_run_id=pipeline_run_id,
            dataset_name=dataset_name,
            dataset_hash=dataset_hash,
            seed=seed,
            overall_status=PipelineStatus.SUCCESS,
            start_time=start_time,
            stages={
                StageName.INGESTION_AND_VALIDATION.value: StageContract(
                    stage_name=StageName.INGESTION_AND_VALIDATION
                ),
                StageName.PERSISTENCE.value: StageContract(
                    stage_name=StageName.PERSISTENCE
                ),
                StageName.CORRELATION.value: StageContract(
                    stage_name=StageName.CORRELATION
                ),
                StageName.GRAPH.value: StageContract(stage_name=StageName.GRAPH),
                StageName.TEMPORAL.value: StageContract(stage_name=StageName.TEMPORAL),
                StageName.FEATURES.value: StageContract(stage_name=StageName.FEATURES),
                StageName.ML.value: StageContract(stage_name=StageName.ML),
                StageName.INTELLIGENCE.value: StageContract(
                    stage_name=StageName.INTELLIGENCE
                ),
            },
            metadata={
                "ml_entity_scope": ml_entity_scope.value,
                "input_file_count": len(input_files),
            },
        )

        ingestion_results: List[IngestionResult] = []
        ingestion_run_ids: List[str] = []
        correlation_run_id: Optional[uuid.UUID] = None
        graph_run_id: Optional[uuid.UUID] = None
        temporal_run_id: Optional[uuid.UUID] = None
        feature_run_id: Optional[uuid.UUID] = None
        inference_run_id: Optional[uuid.UUID] = None
        priority_run_id: Optional[uuid.UUID] = None

        # =====================================================================
        # STAGE 1: INGESTION AND VALIDATION (Phase 2)
        # =====================================================================
        s1 = manifest.stages[StageName.INGESTION_AND_VALIDATION.value]
        s1.mark_running()
        s1.input_scope = {"files": [str(f) for f in input_files]}
        try:
            pipeline = IngestionPipeline(config=DEFAULT_INGESTION_CONFIG)
            total_recs = 0
            valid_recs = 0
            quarantined_recs = 0

            for f_path in input_files:
                p = Path(f_path)
                if not p.exists():
                    raise FileNotFoundError(f"Input evidence file not found: {p}")
                # Exclude ground truth files from ingestion (firewall invariant)
                if "ground_truth" in p.name.lower():
                    logger.info("Skipping ground_truth file in operational ingestion: %s", p.name)
                    continue

                res = pipeline.ingest_file(p)
                ingestion_results.append(res)
                ingestion_run_ids.append(res.manifest.run_id)
                num_valid = len(res.valid_records)
                num_quarantined = len(res.quarantined_records)
                total_recs += (num_valid + num_quarantined)
                valid_recs += num_valid
                quarantined_recs += num_quarantined

            s1.mark_completed(
                run_id=ingestion_run_ids[0] if ingestion_run_ids else str(uuid.uuid4()),
                output_scope={"ingestion_run_ids": ingestion_run_ids},
                record_counts={
                    "total_records": total_recs,
                    "valid_records": valid_recs,
                    "quarantined_records": quarantined_recs,
                },
                provenance_references=[str(f) for f in input_files],
            )
        except Exception as e:
            logger.exception("Stage 1 Ingestion and Validation failed: %s", e)
            s1.mark_failed(e)
            self._abort_downstream(manifest, StageName.PERSISTENCE)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 2: PERSISTENCE (Phase 3)
        # =====================================================================
        s2 = manifest.stages[StageName.PERSISTENCE.value]
        s2.mark_running()
        s2.input_scope = {"ingestion_run_ids": ingestion_run_ids}
        try:
            persistence_service = EvidencePersistenceService()
            persisted_valid = 0
            persisted_quarantined = 0
            duplicates = 0
            conflicts = 0

            with self.session_factory() as session:
                for res in ingestion_results:
                    report = persistence_service.persist_ingestion_result(session, res)
                    persisted_valid += report.persisted_valid
                    persisted_quarantined += report.persisted_quarantined
                    duplicates += report.duplicate_records
                    conflicts += report.conflict_records
                session.commit()

            s2.mark_completed(
                run_id=ingestion_run_ids[0] if ingestion_run_ids else None,
                output_scope={"status": "PERSISTED"},
                record_counts={
                    "persisted_valid": persisted_valid,
                    "persisted_quarantined": persisted_quarantined,
                    "duplicate_records": duplicates,
                    "conflict_records": conflicts,
                },
                provenance_references=ingestion_run_ids,
            )
        except Exception as e:
            logger.exception("Stage 2 Persistence failed: %s", e)
            s2.mark_failed(e)
            self._abort_downstream(manifest, StageName.CORRELATION)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 3: CORRELATION (Phase 4)
        # =====================================================================
        s3 = manifest.stages[StageName.CORRELATION.value]
        s3.mark_running()
        try:
            correlation_service = CorrelationEngineService()
            with self.session_factory() as session:
                summary = correlation_service.run_correlation(
                    session, CorrelationRunRequest()
                )
                session.commit()
                correlation_run_id = summary.run_id

            s3.mark_completed(
                run_id=str(correlation_run_id),
                output_scope={"correlation_status": summary.status},
                record_counts={
                    "candidates_evaluated": summary.candidates_evaluated,
                    "correlations_created": summary.correlations_created,
                    "correlations_duplicate": summary.correlations_duplicate,
                },
            )
        except Exception as e:
            logger.exception("Stage 3 Correlation failed: %s", e)
            s3.mark_failed(e)
            self._abort_downstream(manifest, StageName.GRAPH)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 4: GRAPH PROJECTION (Phase 5)
        # =====================================================================
        s4 = manifest.stages[StageName.GRAPH.value]
        s4.mark_running()
        try:
            graph_service = EvidenceGraphService()
            with self.session_factory() as session:
                projection, graph_run = graph_service.build_and_validate_projection(
                    session, GraphBuildRequest(validate_projection=False)
                )
                session.commit()
                graph_run_id = graph_run.id
                graph_hash = projection.canonical_hash
                num_nodes = projection.graph.number_of_nodes()
                num_edges = projection.graph.number_of_edges()

            s4.mark_completed(
                run_id=str(graph_run_id),
                output_scope={"status": "PROJECTED"},
                record_counts={
                    "total_nodes": num_nodes,
                    "total_edges": num_edges,
                },
                result_hash=graph_hash,
            )
        except Exception as e:
            logger.exception("Stage 4 Graph failed: %s", e)
            s4.mark_failed(e)
            self._abort_downstream(manifest, StageName.TEMPORAL)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 5: TEMPORAL INTELLIGENCE (Phase 6)
        # =====================================================================
        s5 = manifest.stages[StageName.TEMPORAL.value]
        s5.mark_running()
        try:
            with self.session_factory() as session:
                temporal_service = TemporalIntelligenceService(session)
                temp_resp = temporal_service.execute_analysis(TemporalAnalysisRequest())
                session.commit()
                temporal_run_id = temp_resp.run_id

            s5.mark_completed(
                run_id=str(temporal_run_id),
                output_scope={"status": temp_resp.status},
                record_counts={"findings_count": temp_resp.findings_count},
                result_hash=temp_resp.canonical_result_hash,
            )
        except Exception as e:
            logger.exception("Stage 5 Temporal failed: %s", e)
            s5.mark_failed(e)
            self._abort_downstream(manifest, StageName.FEATURES)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 6: BEHAVIORAL FEATURES (Phase 7)
        # =====================================================================
        s6 = manifest.stages[StageName.FEATURES.value]
        s6.mark_running()
        try:
            with self.session_factory() as session:
                feature_service = BehavioralFeatureService(session)
                feat_resp = feature_service.execute_feature_extraction(
                    FeatureExtractionRequest(
                        entity_types=["IP", "TRANSACTION", "ADDRESS"]
                    )
                )
                session.commit()
                feature_run_id = feat_resp.run_id

            s6.mark_completed(
                run_id=str(feature_run_id),
                output_scope={"status": feat_resp.status},
                record_counts={
                    "total_records": feat_resp.total_records_generated,
                    "entities_processed": feat_resp.total_entities_processed,
                },
                result_hash=feat_resp.canonical_result_hash,
            )
        except Exception as e:
            logger.exception("Stage 6 Features failed: %s", e)
            s6.mark_failed(e)
            self._abort_downstream(manifest, StageName.ML)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 7: AI/ML ANOMALY ENGINE (Phase 8)
        # =====================================================================
        s7 = manifest.stages[StageName.ML.value]
        s7.mark_running()
        try:
            model_id = f"isoforest_{ml_entity_scope.value.lower()}_{pipeline_run_id[:8]}"
            with self.session_factory() as session:
                ml_service = MLService(session)
                train_resp = ml_service.train_model(
                    MLTrainingRequest(
                        model_id=model_id,
                        entity_scope=ml_entity_scope,
                        feature_run_id=feature_run_id,
                        random_state=seed or 42,
                    )
                )
                session.commit()

                inf_resp = ml_service.run_inference(
                    MLInferenceRequest(
                        model_id=train_resp.model_id,
                        model_version=train_resp.model_version,
                        feature_run_id=feature_run_id,
                    )
                )
                session.commit()
                inference_run_id = inf_resp.inference_run_id

            s7.mark_completed(
                run_id=str(inference_run_id),
                output_scope={
                    "model_id": train_resp.model_id,
                    "training_run_id": str(train_resp.training_run_id),
                    "inference_run_id": str(inference_run_id),
                },
                record_counts={
                    "entities_trained": train_resp.total_entities_trained,
                    "entities_evaluated": inf_resp.total_entities_evaluated,
                    "anomalies_flagged": inf_resp.total_anomalies_flagged,
                },
                result_hash=inf_resp.canonical_result_hash,
            )
        except Exception as e:
            logger.exception("Stage 7 ML failed: %s", e)
            s7.mark_failed(e)
            self._abort_downstream(manifest, StageName.INTELLIGENCE)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # =====================================================================
        # STAGE 8: INVESTIGATIVE INTELLIGENCE (Phase 9)
        # =====================================================================
        s8 = manifest.stages[StageName.INTELLIGENCE.value]
        s8.mark_running()
        try:
            with self.session_factory() as session:
                intel_service = InvestigativeIntelligenceService(session)
                intel_resp = intel_service.run_intelligence_pipeline(
                    feature_run_id=feature_run_id,
                    inference_run_id=inference_run_id,
                    temporal_run_id=temporal_run_id,
                    correlation_run_id=correlation_run_id,
                )
                session.commit()
                priority_run_id = intel_resp.id

            s8.mark_completed(
                run_id=str(priority_run_id),
                output_scope={"status": intel_resp.status},
                record_counts={
                    "priorities_evaluated": intel_resp.total_entities_evaluated,
                    "critical_count": intel_resp.priority_band_counts.get("CRITICAL", 0) if isinstance(intel_resp.priority_band_counts, dict) else 0,
                    "high_count": intel_resp.priority_band_counts.get("HIGH", 0) if isinstance(intel_resp.priority_band_counts, dict) else 0,
                    "medium_count": intel_resp.priority_band_counts.get("MEDIUM", 0) if isinstance(intel_resp.priority_band_counts, dict) else 0,
                    "low_count": intel_resp.priority_band_counts.get("LOW", 0) if isinstance(intel_resp.priority_band_counts, dict) else 0,
                },
                result_hash=intel_resp.canonical_result_hash,
            )
        except Exception as e:
            logger.exception("Stage 8 Intelligence failed: %s", e)
            s8.mark_failed(e)
            manifest.finalize()
            self._save_manifest(manifest)
            return manifest

        # Finalize and persist manifest
        manifest.finalize()
        self._save_manifest(manifest)
        return manifest

    def _abort_downstream(
        self, manifest: PipelineRunManifest, from_stage: StageName
    ) -> None:
        """Mark all stages from from_stage onward as SKIPPED."""
        stage_order = [
            StageName.INGESTION_AND_VALIDATION,
            StageName.PERSISTENCE,
            StageName.CORRELATION,
            StageName.GRAPH,
            StageName.TEMPORAL,
            StageName.FEATURES,
            StageName.ML,
            StageName.INTELLIGENCE,
        ]
        skip = False
        for s in stage_order:
            if s == from_stage:
                skip = True
            if skip:
                manifest.stages[s.value].mark_skipped(
                    f"Aborted due to failure in upstream stage."
                )

    def _compute_dataset_hash(self, files: List[str | Path]) -> str:
        """Compute deterministic SHA-256 digest across raw input files."""
        hasher = hashlib.sha256()
        for f in sorted(files, key=lambda p: str(p)):
            p = Path(f)
            if p.exists() and p.is_file():
                hasher.update(p.name.encode("utf-8"))
                with open(p, "rb") as fp:
                    while chunk := fp.read(65536):
                        hasher.update(chunk)
        return hasher.hexdigest()

    def _save_manifest(self, manifest: PipelineRunManifest) -> None:
        """Persist machine-readable run manifest to disk."""
        path = os.path.join(self.manifest_dir, f"{manifest.pipeline_run_id}.json")
        with open(path, "w", encoding="utf-8") as fp:
            fp.write(manifest.model_dump_json(indent=2))
        logger.info("Saved pipeline run manifest: %s", path)
