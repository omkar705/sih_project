"""Scientific benchmark runner for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Coordinates full post-hoc scientific evaluation against ground truth,
emitting structured JSON and human-readable Markdown reports.
"""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
import uuid

from sqlalchemy.orm import Session

from app.db.models.intelligence import InvestigativePriorityModel, InvestigativePriorityRunModel
from app.db.session import get_session_factory
from app.evaluation.ablations import AblationStudyRunner
from app.evaluation.data_quality import DataQualityValidator
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.evaluation.provenance_validator import ProvenanceValidator
from app.evaluation.schemas import ScientificBenchmarkReport
from app.evaluation.sensitivity import SensitivityAnalyzer
from app.evaluation.stability import ModelStabilityEvaluator
from app.pipeline.contracts import PipelineRunManifest


class BenchmarkRunner:
    """Coordinates full scientific evaluation, ablation, sensitivity, and reporting."""

    def __init__(
        self,
        session_factory: Optional[Callable[[], Session]] = None,
        report_dir: str = "data/evaluation/reports",
    ):
        self.session_factory = session_factory or get_session_factory()
        self.report_dir = report_dir
        os.makedirs(self.report_dir, exist_ok=True)

    def execute_benchmark(
        self,
        ground_truth: GroundTruthLoader,
        pipeline_manifest: Optional[PipelineRunManifest] = None,
        priority_run_id: Optional[uuid.UUID] = None,
        stability_seeds: Optional[List[int]] = None,
    ) -> ScientificBenchmarkReport:
        """Run complete scientific benchmark evaluation."""
        benchmark_id = f"bench_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"

        with self.session_factory() as session:
            # 1. Resolve target priority run
            q = session.query(InvestigativePriorityRunModel)
            if priority_run_id:
                p_run = q.filter_by(id=priority_run_id).first()
            else:
                p_run = q.order_by(InvestigativePriorityRunModel.created_at.desc()).first()

            if not p_run:
                raise ValueError("No investigative priority run found to evaluate.")

            effective_priority_run_id = p_run.id

            # 2. Extract operational priority rankings
            priorities = (
                session.query(InvestigativePriorityModel)
                .filter_by(priority_run_id=effective_priority_run_id)
                .order_by(InvestigativePriorityModel.priority_score.desc())
                .all()
            )
            ranked_entities = [
                (p.entity_id, float(p.priority_score)) for p in priorities
            ]

            # 3. Scientific Metrics Calculator
            metrics_calc = ScientificMetricsCalculator(ground_truth)
            ranking_metrics, curve_metrics, scenario_metrics = metrics_calc.evaluate_ranked_entities(
                ranked_entities
            )

            # 4. Evaluation-Only Ablation Study
            ablation_runner = AblationStudyRunner(session, ground_truth)
            ablation_report = ablation_runner.run_ablation_study(
                priority_run_id=effective_priority_run_id
            )

            # 5. Sensitivity Sweeps (hops <= 2)
            sensitivity_analyzer = SensitivityAnalyzer(session, ground_truth)
            sensitivity_report = sensitivity_analyzer.run_full_sensitivity_sweep(
                priority_run_id=effective_priority_run_id
            )

            # 6. Model Stability Distribution
            stability_evaluator = ModelStabilityEvaluator(session)
            # Use small seed subset for fast benchmark if default
            seeds = stability_seeds or [42, 101, 7]
            stability_report = stability_evaluator.evaluate_stability(
                seeds=seeds
            )

            # 7. 12-Point Data Quality Audit
            dq_validator = DataQualityValidator(session)
            dq_report = dq_validator.run_all_checks()

            # 8. Provenance Custody Audit
            prov_validator = ProvenanceValidator(session)
            prov_report = prov_validator.audit_provenance_chains()

            # 9. Assemble Complete Report
            dataset_name = pipeline_manifest.dataset_name if pipeline_manifest else "synthetic_dataset"
            dataset_hash = pipeline_manifest.dataset_hash if pipeline_manifest else "unknown_hash"
            pipe_id = pipeline_manifest.pipeline_run_id if pipeline_manifest else str(uuid.uuid4())
            seed = pipeline_manifest.seed if pipeline_manifest else None

            report = ScientificBenchmarkReport(
                benchmark_id=benchmark_id,
                timestamp=datetime.now(timezone.utc),
                dataset_name=dataset_name,
                dataset_hash=dataset_hash,
                pipeline_run_id=pipe_id,
                seed=seed,
                ranking_metrics=ranking_metrics,
                curve_metrics=curve_metrics,
                scenario_metrics=scenario_metrics,
                ablation_report=ablation_report,
                sensitivity_report=sensitivity_report,
                stability_report=stability_report,
                data_quality_report=dq_report,
                provenance_report=prov_report,
            )

            # 10. Persist JSON and Markdown Reports
            self._save_reports(report)
            return report

    def _save_reports(self, report: ScientificBenchmarkReport) -> None:
        """Save machine-readable JSON and human-readable Markdown artifacts."""
        json_path = Path(self.report_dir) / f"{report.benchmark_id}.json"
        with open(json_path, "w", encoding="utf-8") as fp:
            fp.write(report.model_dump_json(indent=2))

        md_path = Path(self.report_dir) / f"{report.benchmark_id}.md"
        with open(md_path, "w", encoding="utf-8") as fp:
            fp.write(self._format_markdown_report(report))

    def _format_markdown_report(self, r: ScientificBenchmarkReport) -> str:
        """Generate formatted scientific evaluation report."""
        rm = r.ranking_metrics
        cm = r.curve_metrics
        sm = r.scenario_metrics

        md = f"""# Scientific Validation Benchmark Report: {r.benchmark_id}

- **Timestamp**: {r.timestamp.isoformat()}
- **Dataset**: {r.dataset_name} (Hash: `{r.dataset_hash[:16]}...`)
- **Pipeline Run ID**: `{r.pipeline_run_id}`
- **Random Seed**: {r.seed}

---

## 1. Primary Ranking & Detection Metrics
*Scores represent ordinal investigative prioritization rankings, NOT calibrated probabilities of guilt.*

| Metric | K=5 | K=10 | K=20 | K=50 |
| :--- | :---: | :---: | :---: | :---: |
| **Precision@K** | {rm.precision_at_k.get(5, 0.0)} | {rm.precision_at_k.get(10, 0.0)} | {rm.precision_at_k.get(20, 0.0)} | {rm.precision_at_k.get(50, 0.0)} |
| **Recall@K** | {rm.recall_at_k.get(5, 0.0)} | {rm.recall_at_k.get(10, 0.0)} | {rm.recall_at_k.get(20, 0.0)} | {rm.recall_at_k.get(50, 0.0)} |
| **NDCG@K** | {rm.ndcg_at_k.get(5, 0.0)} | {rm.ndcg_at_k.get(10, 0.0)} | {rm.ndcg_at_k.get(20, 0.0)} | {rm.ndcg_at_k.get(50, 0.0)} |
| **Top-K Yield (Verified Leads)** | {rm.top_k_yield.get(5, 0)} | {rm.top_k_yield.get(10, 0)} | {rm.top_k_yield.get(20, 0)} | {rm.top_k_yield.get(50, 0)} |

- **Mean Reciprocal Rank (MRR)**: {rm.mrr}
- **PR-AUC (Precision-Recall Area)**: {cm.pr_auc}
- **ROC-AUC**: {cm.roc_auc}
- **FPR @ T=60.0**: {cm.fpr_at_default_threshold} | **FNR @ T=60.0**: {cm.fnr_at_default_threshold}
- **Scenario Detection Coverage (Top-20)**: {sm.scenarios_covered_in_top_20} / {sm.total_suspicious_scenarios} ({round(sm.scenario_coverage_ratio * 100.0, 1)}%)

---

## 2. Evaluation-Only Signal Ablation Study
*{r.ablation_report.methodology_statement}*

| Configuration | Precision@10 | Precision@20 | Recall@20 | PR-AUC | MRR | Top-20 Yield |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Full Signal Set** | {r.ablation_report.full_signal_metrics.precision_at_10} | {r.ablation_report.full_signal_metrics.precision_at_20} | {r.ablation_report.full_signal_metrics.recall_at_20} | {r.ablation_report.full_signal_metrics.pr_auc} | {r.ablation_report.full_signal_metrics.mrr} | {r.ablation_report.full_signal_metrics.top_k_yield_20} |
"""
        for a in r.ablation_report.ablations:
            md += f"| **{a.configuration_name}** | {a.precision_at_10} | {a.precision_at_20} | {a.recall_at_20} | {a.pr_auc} | {a.mrr} | {a.top_k_yield_20} |\n"

        md += f"""
---

## 3. Parameter Sensitivity & Stability
- **Operational Graph Expansion Sensitivity**: Bounded to `hops in [1, 2]`.
- **Model Stability across Seeds {r.stability_report.tested_seeds}**:
  - Spearman rank correlation ($\rho$): Mean={r.stability_report.spearman_rho_mean}, Min={r.stability_report.spearman_rho_min}, Max={r.stability_report.spearman_rho_max}
  - Top-10 Jaccard similarity: {r.stability_report.top_k_jaccard_similarity.get(10, 0.0)}
  - Mean score variation (MAD): {r.stability_report.mean_score_variation}

---

## 4. 12-Point Data Quality & Custody Provenance
- **Data Quality Checks**: {r.data_quality_report.checks_passed} / {r.data_quality_report.checks_passed + r.data_quality_report.checks_failed} passed (All Passed: {r.data_quality_report.all_passed})
- **Custody Chains Verified**: {r.provenance_report.chains_verified} (All Intact: {r.provenance_report.all_chains_intact})

---

## 5. Scientific Claim Discipline & Disclaimer
> {r.claim_discipline_statement}
"""
        return md
