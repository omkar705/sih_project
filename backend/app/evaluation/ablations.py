"""Evaluation-only signal family ablation analysis for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

STRICT ARCHITECTURAL INVARIANT:
Phase 9 production scoring methodology is SEALED and IMMUTABLE.
Ablations are evaluated exclusively within this evaluation module as comparative
benchmark ranking scores. They NEVER overwrite, alter, or mutate Phase 9 weights,
confidence bounds, or production database records.
"""

from typing import Any, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.db.models.intelligence import (
    InvestigativePriorityModel,
    InvestigativePriorityRunModel,
    InvestigativeSignalModel,
)
from app.db.models.ml import MLAnomalyResultModel
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.evaluation.schemas import AblationReport, AblationResultItem


class AblationStudyRunner:
    """Computes evaluation-only ranking comparisons across signal family subsets."""

    def __init__(self, session: Session, ground_truth: GroundTruthLoader):
        self.session = session
        self.gt = ground_truth
        self.metrics_calc = ScientificMetricsCalculator(ground_truth)

    def run_ablation_study(
        self,
        priority_run_id: Optional[uuid.UUID] = None,
    ) -> AblationReport:
        """Execute all 5 comparative benchmark ranking evaluations."""
        # 1. Resolve target priority run
        run_query = self.session.query(InvestigativePriorityRunModel)
        if priority_run_id:
            run_model = run_query.filter_by(id=priority_run_id).first()
        else:
            run_model = run_query.order_by(
                InvestigativePriorityRunModel.created_at.desc()
            ).first()

        if not run_model:
            raise ValueError("No investigative priority run found for ablation study.")

        # 2. Fetch all priority records and atomic signals for this run
        priorities = (
            self.session.query(InvestigativePriorityModel)
            .filter_by(priority_run_id=run_model.id)
            .all()
        )
        prio_ids = [p.id for p in priorities]
        signals = (
            self.session.query(InvestigativeSignalModel)
            .filter(InvestigativeSignalModel.priority_id.in_(prio_ids))
            .all()
            if prio_ids
            else []
        )

        # Index signals by (entity_id, source_subsystem)
        signals_by_entity: Dict[str, Dict[str, List[InvestigativeSignalModel]]] = {}
        for s in signals:
            subsystems = signals_by_entity.setdefault(s.entity_id, {})
            subsystems.setdefault(s.source_subsystem, []).append(s)

        # Map entity priority for full production baseline
        full_scores: List[Tuple[str, float]] = [
            (p.entity_id, float(p.priority_score)) for p in priorities
        ]

        # 3. Compute Evaluation-Only Ranking Scores for each Ablation
        ml_only_scores: List[Tuple[str, float]] = []
        temp_graph_scores: List[Tuple[str, float]] = []
        corr_beh_scores: List[Tuple[str, float]] = []
        no_cross_scores: List[Tuple[str, float]] = []

        for p in priorities:
            e_id = p.entity_id
            e_sigs = signals_by_entity.get(e_id, {})

            ml_sigs = e_sigs.get("ML", [])
            temp_sigs = e_sigs.get("TEMPORAL", [])
            graph_sigs = e_sigs.get("GRAPH", [])
            corr_sigs = e_sigs.get("CORRELATION", [])
            beh_sigs = e_sigs.get("BEHAVIORAL", [])

            # ML Only: average normalized intensity of ML signals
            if ml_sigs:
                ml_score = sum(s.normalized_intensity for s in ml_sigs) / len(ml_sigs)
            else:
                ml_score = 0.0
            ml_only_scores.append((e_id, ml_score * 100.0))

            # Temporal + Graph
            tg_sigs = temp_sigs + graph_sigs
            if tg_sigs:
                tg_score = sum(s.normalized_intensity for s in tg_sigs) / len(tg_sigs)
            else:
                tg_score = 0.0
            temp_graph_scores.append((e_id, tg_score * 100.0))

            # Correlation + Behavioral
            cb_sigs = corr_sigs + beh_sigs
            if cb_sigs:
                cb_score = sum(s.normalized_intensity for s in cb_sigs) / len(cb_sigs)
            else:
                cb_score = 0.0
            corr_beh_scores.append((e_id, cb_score * 100.0))

            # No Cross-Layer: ML + Temporal + Graph + Behavioral (zero correlation)
            no_cross_sigs = ml_sigs + temp_sigs + graph_sigs + beh_sigs
            if no_cross_sigs:
                nc_score = sum(s.normalized_intensity for s in no_cross_sigs) / len(no_cross_sigs)
            else:
                nc_score = 0.0
            no_cross_scores.append((e_id, nc_score * 100.0))

        # 4. Evaluate metrics for each configuration
        full_res = self._evaluate_config(
            "FULL_SIGNAL_SET",
            "Complete multi-signal architecture (ML + Temporal + Graph + Correlation + Behavioral)",
            full_scores,
        )

        abl_ml = self._evaluate_config(
            "ABLATION_ML_ONLY",
            "Evaluation ranking utilizing exclusively ML anomaly detection signals",
            ml_only_scores,
        )

        abl_tg = self._evaluate_config(
            "ABLATION_TEMPORAL_GRAPH",
            "Evaluation ranking utilizing temporal dynamics and graph structural metrics",
            temp_graph_scores,
        )

        abl_cb = self._evaluate_config(
            "ABLATION_CORRELATION_BEHAVIORAL",
            "Evaluation ranking utilizing cross-layer co-occurrence and behavioral profile metrics",
            corr_beh_scores,
        )

        abl_nc = self._evaluate_config(
            "ABLATION_NO_CROSS_LAYER",
            "Evaluation ranking excluding cross-layer network-to-blockchain correlation signals",
            no_cross_scores,
        )

        return AblationReport(
            full_signal_metrics=full_res,
            ablations=[abl_ml, abl_tg, abl_cb, abl_nc],
            methodology_statement=(
                "Synthetic benchmark evaluation ranking — Not Phase 9 production priority score."
            ),
        )

    def _evaluate_config(
        self, name: str, description: str, scores: List[Tuple[str, float]]
    ) -> AblationResultItem:
        """Helper evaluating standard comparison metrics on an evaluation ranking."""
        rm, cm, _ = self.metrics_calc.evaluate_ranked_entities(scores)
        return AblationResultItem(
            configuration_name=name,
            description=description,
            precision_at_10=rm.precision_at_k.get(10, 0.0),
            precision_at_20=rm.precision_at_k.get(20, 0.0),
            recall_at_20=rm.recall_at_k.get(20, 0.0),
            pr_auc=cm.pr_auc,
            mrr=rm.mrr,
            top_k_yield_20=rm.top_k_yield.get(20, 0),
        )
