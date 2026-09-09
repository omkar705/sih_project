"""Service orchestration facade for Phase 9 Investigative Intelligence Layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. End-to-End Determinism: Identical inputs produce identical priority scores,
   ranks, deterministic keys, and canonical run hashes.
2. Anti-Double-Counting Multiplier: Corroboration multiplier applies ONLY to genuinely
   independent active subsystems verified via provenance overlap audit.
3. Air-Gap & Immutability: Upstream phases 3–8 are consumed strictly read-only.
4. Ground-Truth Firewall: Synthetic ground truth labels are strictly isolated and never
   used in priority scoring, threshold tuning, or API responses.
"""

from collections import Counter
from datetime import datetime, timezone
import logging
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.intelligence.canonical import compute_canonical_run_hash
from app.intelligence.explanation import generate_investigative_explanation
from app.intelligence.fusion import fuse_signals
from app.intelligence.models import (
    AtomicSignal,
    ExplanationResult,
    PriorityBand,
    PriorityConfiguration,
    PriorityEvaluation,
)
from app.intelligence.priority import (
    evaluate_entity_priority,
    rank_priority_evaluations,
)
from app.intelligence.repository import InvestigativeRepository
from app.intelligence.schemas import (
    EntityIntelligenceResponse,
    EntityPriorityDetailResponse,
    EntitySearchItem,
    EntitySearchResponse,
    GraphNeighborhoodResponse,
    GraphPathResponse,
    InvestigativeExplanationResponse,
    PrioritiesListResponse,
    PriorityListItem,
    PriorityRunResponse,
    PriorityRunsListResponse,
    TimelineResponse,
)
from app.intelligence.signals import (
    extract_behavioral_signals,
    extract_correlation_signals,
    extract_ml_signals,
    extract_temporal_signals,
)

logger = logging.getLogger(__name__)


class InvestigativeIntelligenceService:
    """Orchestrator for multi-signal fusion, priority scoring, and forensic explainability."""

    def __init__(self, db: Session):
        self.db = db
        self.repo = InvestigativeRepository(db)

    # =========================================================================
    # Pipeline Execution
    # =========================================================================

    def run_intelligence_pipeline(
        self,
        feature_run_id: Optional[uuid.UUID] = None,
        inference_run_id: Optional[uuid.UUID] = None,
        temporal_run_id: Optional[uuid.UUID] = None,
        correlation_run_id: Optional[uuid.UUID] = None,
        custom_parameters: Optional[Dict[str, Any]] = None,
    ) -> PriorityRunResponse:
        """Execute full evidence fusion, independence audit, priority ranking, and explainability."""
        start_time = time.perf_counter()
        cfg = PriorityConfiguration()
        params = custom_parameters or cfg.to_dict()

        # 1. Resolve upstream run IDs if not explicitly passed
        eff_inf_run = inference_run_id or (
            self.repo.get_latest_inference_run().id
            if self.repo.get_latest_inference_run()
            else None
        )
        eff_feat_run = feature_run_id or (
            self.repo.get_latest_feature_run().id
            if self.repo.get_latest_feature_run()
            else None
        )
        eff_temp_run = temporal_run_id or (
            self.repo.get_latest_temporal_run().id
            if self.repo.get_latest_temporal_run()
            else None
        )
        eff_corr_run = correlation_run_id or (
            self.repo.get_latest_correlation_run().id
            if self.repo.get_latest_correlation_run()
            else None
        )

        input_scope = {
            "inference_run_id": str(eff_inf_run) if eff_inf_run else None,
            "feature_run_id": str(eff_feat_run) if eff_feat_run else None,
            "temporal_run_id": str(eff_temp_run) if eff_temp_run else None,
            "correlation_run_id": str(eff_corr_run) if eff_corr_run else None,
        }

        # 2. Create priority run audit log
        priority_run = self.repo.create_priority_run(
            pipeline_version=cfg.methodology_version,
            input_scope=input_scope,
            parameters=params,
        )
        self.db.commit()

        try:
            # 3. Extract atomic signals from upstream subsystems (read-only)
            all_signals: List[AtomicSignal] = []

            # ML Subsystem
            if eff_inf_run:
                ml_results = self.repo.fetch_ml_results(eff_inf_run)
                ml_explanations = self.repo.fetch_ml_explanations(eff_inf_run)
                ml_signals = extract_ml_signals(ml_results, ml_explanations, cfg)
                all_signals.extend(ml_signals)

            # Temporal Subsystem
            if eff_temp_run:
                temp_findings = self.repo.fetch_temporal_findings(eff_temp_run)
                temp_signals = extract_temporal_signals(temp_findings, cfg)
                all_signals.extend(temp_signals)

            # Correlation Subsystem
            if eff_corr_run:
                corrs, prov_map = self.repo.fetch_correlations(eff_corr_run)
                corr_signals = extract_correlation_signals(corrs, prov_map, cfg)
                all_signals.extend(corr_signals)

            # Behavioral Subsystem
            if eff_feat_run:
                feat_records = self.repo.fetch_behavioral_features(eff_feat_run)
                feat_signals = extract_behavioral_signals(feat_records, cfg)
                all_signals.extend(feat_signals)

            # 4. Multi-Signal Evidence Fusion & Independence Audit
            fused_entities = fuse_signals(all_signals, cfg)

            # 5. Evaluate entity priority and confidence
            evaluations: List[PriorityEvaluation] = []
            for (e_type, e_id), fused in fused_entities.items():
                has_conflicts = self.repo.check_entity_conflicts_or_quarantine(
                    entity_type=e_type, entity_id=e_id
                )
                ev = evaluate_entity_priority(
                    fused=fused,
                    config=cfg,
                    has_conflicts_or_quarantine=has_conflicts,
                )
                evaluations.append(ev)

            # 6. Rank evaluations deterministically
            ranked_evaluations = rank_priority_evaluations(evaluations)

            # 7. Generate math-grounded 7-point explanations
            explanations: List[ExplanationResult] = []
            for ev in ranked_evaluations:
                expl = generate_investigative_explanation(ev)
                explanations.append(expl)

            # 8. Compute canonical run hash and band distribution
            band_counts: Dict[str, int] = {b.value: 0 for b in PriorityBand}
            for ev in ranked_evaluations:
                band_counts[ev.priority_band.value] = (
                    band_counts.get(ev.priority_band.value, 0) + 1
                )

            entity_keys = [ev.deterministic_priority_key for ev in ranked_evaluations]
            canonical_run_hash = compute_canonical_run_hash(params, entity_keys)

            # 9. Persist evaluations, signals, and explanations
            self.repo.persist_evaluations_and_explanations(
                run_id=priority_run.id,
                evaluations=ranked_evaluations,
                explanations=explanations,
            )

            # 10. Complete run
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            completed_run = self.repo.complete_priority_run(
                run_id=priority_run.id,
                total_entities_evaluated=len(ranked_evaluations),
                priority_band_counts=band_counts,
                canonical_result_hash=canonical_run_hash,
                duration_ms=round(duration_ms, 2),
            )
            self.db.commit()

            return PriorityRunResponse.model_validate(completed_run)

        except Exception as exc:
            self.db.rollback()
            logger.exception("Investigative priority pipeline failed: %s", exc)
            self.repo.fail_priority_run(priority_run.id, str(exc))
            self.db.commit()
            raise

    # =========================================================================
    # Query APIs
    # =========================================================================

    def list_priorities(
        self,
        run_id: Optional[uuid.UUID] = None,
        entity_type: Optional[str] = None,
        priority_band: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> PrioritiesListResponse:
        """List prioritized entities with deterministic pagination."""
        total, items = self.repo.list_priorities(
            run_id=run_id,
            entity_type=entity_type,
            priority_band=priority_band,
            min_score=min_score,
            max_score=max_score,
            limit=limit,
            offset=offset,
        )
        return PrioritiesListResponse(
            total_count=total,
            limit=limit,
            offset=offset,
            items=[
                PriorityListItem(
                    id=str(item.id),
                    priority_run_id=str(item.priority_run_id),
                    entity_type=item.entity_type,
                    entity_id=item.entity_id,
                    priority_score=item.priority_score,
                    priority_band=item.priority_band,
                    priority_rank=item.priority_rank,
                    subsystem_scores=item.subsystem_scores,
                    active_subsystems_count=item.active_subsystems_count,
                    independent_evidence_count=item.independent_evidence_count,
                    confidence_score=item.confidence_score,
                    confidence_band=item.confidence_band,
                    created_at=item.created_at,
                )
                for item in items
            ],
        )

    def get_entity_priority(
        self,
        entity_type: str,
        entity_id: str,
        run_id: Optional[uuid.UUID] = None,
    ) -> Optional[EntityPriorityDetailResponse]:
        """Fetch priority details for a specific entity."""
        item = self.repo.get_priority_for_entity(entity_type, entity_id, run_id)
        if not item:
            return None
        return EntityPriorityDetailResponse(
            id=str(item.id),
            priority_run_id=str(item.priority_run_id),
            entity_type=item.entity_type,
            entity_id=item.entity_id,
            priority_score=item.priority_score,
            priority_band=item.priority_band,
            priority_rank=item.priority_rank,
            subsystem_scores=item.subsystem_scores,
            active_subsystems_count=item.active_subsystems_count,
            independent_evidence_count=item.independent_evidence_count,
            total_signals_count=item.total_signals_count,
            confidence_score=item.confidence_score,
            confidence_band=item.confidence_band,
            uncertainty_summary=item.uncertainty_summary,
            suggested_actions=item.suggested_actions,
            supporting_provenance_ids=item.supporting_provenance_ids,
            deterministic_priority_key=item.deterministic_priority_key,
            created_at=item.created_at,
        )

    def get_entity_explanation(
        self,
        entity_type: str,
        entity_id: str,
        run_id: Optional[uuid.UUID] = None,
    ) -> Optional[InvestigativeExplanationResponse]:
        """Fetch 7-point math-grounded explanation for an entity."""
        expl = self.repo.get_explanation_for_entity(entity_type, entity_id, run_id)
        if not expl:
            return None
        return InvestigativeExplanationResponse(
            entity_type=expl.entity_type,
            entity_id=expl.entity_id,
            narrative_summary=expl.narrative_summary,
            contributing_subsystems=expl.contributing_subsystems,
            contributing_signals=expl.contributing_signals,
            evidence_summary=expl.evidence_summary,
            uncertainty_statement=expl.uncertainty_statement,
            recommended_actions=expl.recommended_actions,
            created_at=expl.created_at,
        )

    def get_entity_intelligence(
        self,
        entity_type: str,
        entity_id: str,
        run_id: Optional[uuid.UUID] = None,
    ) -> EntityIntelligenceResponse:
        """Fetch deep consolidated entity intelligence."""
        priority = self.get_entity_priority(entity_type, entity_id, run_id)
        explanation = self.get_entity_explanation(entity_type, entity_id, run_id)

        # Core metrics summary
        core_metrics: Dict[str, Any] = {
            "entity_type": entity_type.strip().upper(),
            "entity_id": entity_id.strip(),
            "has_priority": priority is not None,
        }
        if priority:
            core_metrics.update(
                {
                    "priority_score": priority.priority_score,
                    "priority_band": priority.priority_band,
                    "priority_rank": priority.priority_rank,
                    "confidence_score": priority.confidence_score,
                    "confidence_band": priority.confidence_band,
                    "active_subsystems_count": priority.active_subsystems_count,
                    "independent_evidence_count": priority.independent_evidence_count,
                }
            )

        return EntityIntelligenceResponse(
            entity_type=entity_type.strip().upper(),
            entity_id=entity_id.strip(),
            priority=priority,
            explanation=explanation,
            core_metrics=core_metrics,
        )

    def get_entity_timeline(
        self, entity_type: str, entity_id: str, limit: int = 50, offset: int = 0
    ) -> TimelineResponse:
        """Fetch chronological event timeline for an entity."""
        total, events = self.repo.fetch_entity_timeline(
            entity_type=entity_type, entity_id=entity_id, limit=limit, offset=offset
        )
        return TimelineResponse(
            entity_type=entity_type.strip().upper(),
            entity_id=entity_id.strip(),
            total_events=total,
            events=events,
        )

    def get_entity_graph(
        self, entity_type: str, entity_id: str, hops: int = 1
    ) -> GraphNeighborhoodResponse:
        """Fetch structured graph neighborhood dataset for Phase 10 visualization."""
        safe_hops = min(max(1, hops), 2)
        graph_data = self.repo.fetch_entity_graph_neighborhood(
            entity_type=entity_type, entity_id=entity_id, hops=safe_hops
        )
        return GraphNeighborhoodResponse(**graph_data)

    def get_graph_path(
        self,
        source_type: str,
        source_id: str,
        target_type: str,
        target_id: str,
        max_hops: int = 4,
    ) -> GraphPathResponse:
        """Find bounded shortest relationship path between two graph entities."""
        safe_hops = min(max(1, max_hops), 6)
        path_data = self.repo.find_graph_path(
            source_type=source_type,
            source_id=source_id,
            target_type=target_type,
            target_id=target_id,
            max_hops=safe_hops,
        )
        return GraphPathResponse(**path_data)

    def search_entities(self, query: str, limit: int = 15) -> EntitySearchResponse:
        """Search entities deterministically across IPs, transactions, and addresses."""
        safe_limit = min(max(1, limit), 50)
        items = self.repo.search_entities(query=query, limit=safe_limit)
        return EntitySearchResponse(
            query=query,
            results_count=len(items),
            items=[EntitySearchItem(**item) for item in items],
        )

    def list_runs(
        self, limit: int = 50, offset: int = 0
    ) -> PriorityRunsListResponse:
        """List historical intelligence runs."""
        total, items = self.repo.list_priority_runs(limit=limit, offset=offset)
        return PriorityRunsListResponse(
            total_count=total,
            limit=limit,
            offset=offset,
            items=[PriorityRunResponse.model_validate(item) for item in items],
        )

    def get_run(self, run_id: uuid.UUID) -> Optional[PriorityRunResponse]:
        """Fetch priority run details by UUID."""
        run = self.repo.get_priority_run(run_id)
        if not run:
            return None
        return PriorityRunResponse.model_validate(run)
