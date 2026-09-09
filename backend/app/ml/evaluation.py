"""Offline synthetic benchmark evaluation tool for Phase 8 AI/ML Engine.

CRITICAL ARCHITECTURAL PRINCIPLE:
This module exists exclusively for offline synthetic benchmark validation.
It must NEVER be called, imported, or referenced by the operational ML pipeline
(FeatureMatrixBuilder, Preprocessing, MLTrainingService, MLInferenceService, or MLRepository).

MANDATORY DISCLAIMER:
Synthetic benchmark performance reflects validation against simulated heuristics only.
It does NOT measure real-world criminal detection accuracy and must not be cited
as empirical efficacy in judicial or regulatory proceedings.
"""

from typing import Any
import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc

BENCHMARK_DISCLAIMER = (
    "Synthetic benchmark performance reflects validation against simulated heuristics only. "
    "It does NOT measure real-world criminal detection accuracy and must not be cited "
    "as empirical efficacy in judicial or regulatory proceedings."
)


class MLEvaluationService:
    """Computes diagnostic benchmark metrics against synthetic ground-truth scenarios."""

    @staticmethod
    def evaluate_benchmark(
        entity_ids: list[str],
        normalized_scores: list[float],
        ground_truth_labels: dict[str, str],  # entity_id -> label
        ground_truth_scenarios: dict[str, str] | None = None,  # entity_id -> scenario_category
        top_k_percentiles: list[float] | None = None,
    ) -> dict[str, Any]:
        """Compute synthetic benchmark recall, precision, and distribution metrics.

        Args:
            entity_ids: Ordered list of entity IDs evaluated.
            normalized_scores: Corresponding normalized anomaly scores [0.0 - 100.0].
            ground_truth_labels: Mapping from entity_id to synthetic label (e.g. 'SUSPICIOUS_PEELING_CHAIN' vs 'BENIGN').
            ground_truth_scenarios: Optional mapping from entity_id to scenario category.
            top_k_percentiles: Percentile cutoffs for Recall@K (default [5.0, 10.0, 20.0]).

        Returns:
            Dictionary containing synthetic benchmark report.
        """
        if top_k_percentiles is None:
            top_k_percentiles = [5.0, 10.0, 20.0]

        n = len(entity_ids)
        if n == 0:
            return {
                "disclaimer": BENCHMARK_DISCLAIMER,
                "total_entities": 0,
                "recall_at_k": {},
                "precision_at_k": {},
            }

        scores_arr = np.array(normalized_scores, dtype=np.float64)

        # 1. Binary conversion for synthetic benchmark: is_synthetic_suspicious
        y_true = np.zeros(n, dtype=int)
        for i, eid in enumerate(entity_ids):
            lbl = ground_truth_labels.get(eid, "").upper()
            if "SUSPICIOUS" in lbl or "ANOMALOUS" in lbl or "ATTACK" in lbl or "HEIST" in lbl:
                y_true[i] = 1

        total_suspicious = int(np.sum(y_true))
        total_benign = n - total_suspicious

        # 2. Sort indices by normalized score descending (most anomalous first)
        ranked_indices = np.argsort(-scores_arr)

        recall_at_k: dict[str, float] = {}
        precision_at_k: dict[str, float] = {}

        for pct in top_k_percentiles:
            k = max(1, int(np.ceil(n * (pct / 100.0))))
            top_k_idx = ranked_indices[:k]
            true_positives = int(np.sum(y_true[top_k_idx]))

            rec = (true_positives / total_suspicious) if total_suspicious > 0 else 0.0
            prec = true_positives / k

            k_key = f"top_{int(pct)}pct (k={k})"
            recall_at_k[k_key] = round(rec, 4)
            precision_at_k[k_key] = round(prec, 4)

        # 3. Detection rate by scenario category
        scenario_detection: dict[str, dict[str, Any]] = {}
        if ground_truth_scenarios:
            categories = set(ground_truth_scenarios.values())
            top_10pct_k = max(1, int(np.ceil(n * 0.10)))
            top_10pct_set = set(entity_ids[i] for i in ranked_indices[:top_10pct_k])

            for cat in categories:
                cat_entities = [e for e, c in ground_truth_scenarios.items() if c == cat]
                cat_total = len(cat_entities)
                cat_detected = sum(1 for e in cat_entities if e in top_10pct_set)
                det_rate = (cat_detected / cat_total) if cat_total > 0 else 0.0
                scenario_detection[cat] = {
                    "total": cat_total,
                    "detected_top_10pct": cat_detected,
                    "detection_rate": round(det_rate, 4),
                }

        # 4. Score distribution separation test (Mann-Whitney U)
        mw_statistic: float | None = None
        mw_pvalue: float | None = None
        if total_suspicious > 0 and total_benign > 0:
            susp_scores = scores_arr[y_true == 1]
            benign_scores = scores_arr[y_true == 0]
            try:
                res = stats.mannwhitneyu(susp_scores, benign_scores, alternative="greater")
                mw_statistic = float(res.statistic)
                mw_pvalue = float(res.pvalue)
            except Exception:
                pass

        # 5. Diagnostic ROC-AUC and PR-AUC
        roc_auc: float | None = None
        pr_auc: float | None = None
        if total_suspicious > 0 and total_benign > 0:
            try:
                roc_auc = round(float(roc_auc_score(y_true, scores_arr)), 4)
                prec_curve, rec_curve, _ = precision_recall_curve(y_true, scores_arr)
                pr_auc = round(float(auc(rec_curve, prec_curve)), 4)
            except Exception:
                pass

        return {
            "disclaimer": BENCHMARK_DISCLAIMER,
            "total_entities": n,
            "synthetic_suspicious_count": total_suspicious,
            "synthetic_benign_count": total_benign,
            "recall_at_k": recall_at_k,
            "precision_at_k": precision_at_k,
            "scenario_detection": scenario_detection,
            "mann_whitney_u": {
                "statistic": mw_statistic,
                "p_value": mw_pvalue,
            },
            "diagnostic_auc": {
                "roc_auc": roc_auc,
                "pr_auc": pr_auc,
            },
        }
