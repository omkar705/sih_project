"""Mathematical and scientific evaluation metrics for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

CRITICAL SCIENTIFIC PRINCIPLES:
1. Scores are RANKING SIGNALS, NOT calibrated probabilities of guilt.
2. Ties are broken deterministically by entity_id ascending.
3. Entities without explicit ground truth are treated conservatively as negative.
"""

import math
from typing import Dict, List, Optional, Set, Tuple

from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.schemas import CurveMetrics, RankingMetrics, ScenarioMetrics


class ScientificMetricsCalculator:
    """Calculates scientifically rigorous ranking, curve, and scenario coverage metrics."""

    def __init__(self, ground_truth: GroundTruthLoader):
        self.gt = ground_truth

    def evaluate_ranked_entities(
        self,
        ranked_entities: List[Tuple[str, float]],
        k_values: Optional[List[int]] = None,
        operational_threshold: float = 60.0,
    ) -> Tuple[RankingMetrics, CurveMetrics, ScenarioMetrics]:
        """Compute complete suite of ranking, curve, and scenario metrics.

        Args:
            ranked_entities: List of (entity_id, score) pairs.
            k_values: List of cutoffs to evaluate (default: [5, 10, 20, 50]).
            operational_threshold: Default binary decision threshold for FPR/FNR.
        """
        ks = k_values or [5, 10, 20, 50]

        # 1. Deterministic sort: descending by score, then ascending by entity_id
        sorted_entities = sorted(
            ranked_entities,
            key=lambda x: (-x[1], str(x[0])),
        )

        all_suspicious = self.gt.get_all_suspicious_entities()
        total_positives = len(all_suspicious)

        # 2. Ranking Metrics
        p_at_k: Dict[int, float] = {}
        r_at_k: Dict[int, float] = {}
        ndcg_at_k: Dict[int, float] = {}
        top_k_yield: Dict[int, int] = {}
        top_k_yield_ratio: Dict[int, float] = {}

        for k in ks:
            cutoff = sorted_entities[:k]
            k_effective = max(1, k)
            hits = sum(1 for e_id, _ in cutoff if self.gt.is_suspicious(e_id))

            p_at_k[k] = round(hits / k_effective, 4)
            r_at_k[k] = round(hits / total_positives, 4) if total_positives > 0 else 0.0
            ndcg_at_k[k] = round(self._compute_ndcg(cutoff, total_positives), 4)
            top_k_yield[k] = hits
            top_k_yield_ratio[k] = round(hits / k_effective, 4)

        mrr = round(self._compute_mrr(sorted_entities), 4)

        ranking_metrics = RankingMetrics(
            precision_at_k=p_at_k,
            recall_at_k=r_at_k,
            ndcg_at_k=ndcg_at_k,
            mrr=mrr,
            top_k_yield=top_k_yield,
            top_k_yield_ratio=top_k_yield_ratio,
        )

        # 3. Curve Metrics (PR-AUC, ROC-AUC, FPR/FNR)
        curve_metrics = self._compute_curve_metrics(
            sorted_entities, total_positives, operational_threshold
        )

        # 4. Scenario Coverage
        scenario_metrics = self._compute_scenario_metrics(sorted_entities[:20])

        return ranking_metrics, curve_metrics, scenario_metrics

    def _compute_mrr(self, sorted_entities: List[Tuple[str, float]]) -> float:
        """Mean Reciprocal Rank of first true positive."""
        for rank_idx, (e_id, _) in enumerate(sorted_entities, start=1):
            if self.gt.is_suspicious(e_id):
                return 1.0 / rank_idx
        return 0.0

    def _compute_ndcg(
        self, cutoff: List[Tuple[str, float]], total_positives: int
    ) -> float:
        """Normalized Discounted Cumulative Gain at K."""
        if total_positives == 0 or not cutoff:
            return 0.0

        dcg = 0.0
        for i, (e_id, _) in enumerate(cutoff, start=1):
            rel = 1.0 if self.gt.is_suspicious(e_id) else 0.0
            dcg += rel / math.log2(i + 1)

        # Ideal DCG with all 1s at top up to min(k, total_positives)
        idcg = 0.0
        ideal_hits = min(len(cutoff), total_positives)
        for i in range(1, ideal_hits + 1):
            idcg += 1.0 / math.log2(i + 1)

        if idcg == 0.0:
            return 0.0
        return dcg / idcg

    def _compute_curve_metrics(
        self,
        sorted_entities: List[Tuple[str, float]],
        total_positives: int,
        operational_threshold: float,
    ) -> CurveMetrics:
        """Compute PR-AUC, ROC-AUC, and FPR/FNR at operational threshold."""
        total_entities = len(sorted_entities)
        total_negatives = max(0, total_entities - total_positives)

        if total_entities == 0:
            return CurveMetrics(operational_threshold=operational_threshold)

        # Binary evaluation at operational threshold
        tp = 0
        fp = 0
        tn = 0
        fn = 0

        for e_id, score in sorted_entities:
            is_pos = self.gt.is_suspicious(e_id)
            pred_pos = score >= operational_threshold
            if pred_pos and is_pos:
                tp += 1
            elif pred_pos and not is_pos:
                fp += 1
            elif not pred_pos and is_pos:
                fn += 1
            else:
                tn += 1

        fpr = round(fp / total_negatives, 4) if total_negatives > 0 else 0.0
        fnr = round(fn / total_positives, 4) if total_positives > 0 else 0.0

        # PR and ROC points across all thresholds
        precisions: List[float] = [1.0]
        recalls: List[float] = [0.0]
        tprs: List[float] = [0.0]
        fprs: List[float] = [0.0]

        curr_tp = 0
        curr_fp = 0

        for i, (e_id, _) in enumerate(sorted_entities, start=1):
            if self.gt.is_suspicious(e_id):
                curr_tp += 1
            else:
                curr_fp += 1

            p = curr_tp / i
            r = curr_tp / total_positives if total_positives > 0 else 0.0
            tpr = r
            fpr_pt = curr_fp / total_negatives if total_negatives > 0 else 0.0

            precisions.append(p)
            recalls.append(r)
            tprs.append(tpr)
            fprs.append(fpr_pt)

        # Trapezoidal area for PR-AUC
        pr_auc = 0.0
        for i in range(1, len(recalls)):
            dr = recalls[i] - recalls[i - 1]
            avg_p = (precisions[i] + precisions[i - 1]) / 2.0
            pr_auc += avg_p * dr

        # Trapezoidal area for ROC-AUC
        roc_auc = 0.0
        for i in range(1, len(fprs)):
            dfpr = fprs[i] - fprs[i - 1]
            avg_tpr = (tprs[i] + tprs[i - 1]) / 2.0
            roc_auc += avg_tpr * dfpr

        return CurveMetrics(
            pr_auc=round(max(0.0, min(1.0, pr_auc)), 4),
            roc_auc=round(max(0.0, min(1.0, roc_auc)), 4),
            fpr_at_default_threshold=fpr,
            fnr_at_default_threshold=fnr,
            operational_threshold=operational_threshold,
        )

    def _compute_scenario_metrics(
        self, top_20_entities: List[Tuple[str, float]]
    ) -> ScenarioMetrics:
        """Evaluate detection coverage across all known suspicious-like scenarios."""
        suspicious_scenarios = sorted(self.gt.get_suspicious_scenarios())
        total_scenarios = len(suspicious_scenarios)
        if total_scenarios == 0:
            return ScenarioMetrics()

        top_20_ids = {e_id for e_id, _ in top_20_entities}
        breakdown: Dict[str, bool] = {}
        covered = 0

        for s_id in suspicious_scenarios:
            scen_entities = self.gt.get_entities_by_scenario(s_id)
            is_covered = len(scen_entities.intersection(top_20_ids)) > 0
            breakdown[s_id] = is_covered
            if is_covered:
                covered += 1

        ratio = round(covered / total_scenarios, 4)
        return ScenarioMetrics(
            total_suspicious_scenarios=total_scenarios,
            scenarios_covered_in_top_20=covered,
            scenario_coverage_ratio=ratio,
            scenario_coverage_breakdown=breakdown,
        )
