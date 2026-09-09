"""TEST-M28: Synthetic benchmark evaluation tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from app.ml.evaluation import BENCHMARK_DISCLAIMER, MLEvaluationService


def test_synthetic_benchmark_evaluation():
    """TEST-M28: Verify synthetic evaluation computes Recall@K and includes mandatory disclaimer."""
    entity_ids = [f"entity_{i}" for i in range(20)]
    # Top 2 entities have high anomaly scores
    normalized_scores = [95.0, 90.0] + [20.0 + i for i in range(18)]

    # In synthetic ground truth, entity_0 and entity_1 are synthetic suspicious
    ground_truth_labels = {
        "entity_0": "SUSPICIOUS_PEELING_CHAIN",
        "entity_1": "SUSPICIOUS_RAPID_DISPERSAL",
    }
    ground_truth_scenarios = {
        "entity_0": "PEEL_CHAIN",
        "entity_1": "RAPID_DISPERSAL",
    }

    report = MLEvaluationService.evaluate_benchmark(
        entity_ids=entity_ids,
        normalized_scores=normalized_scores,
        ground_truth_labels=ground_truth_labels,
        ground_truth_scenarios=ground_truth_scenarios,
        top_k_percentiles=[10.0],  # top 10% = top 2 entities
    )

    # 1. Mandatory disclaimer check
    assert report["disclaimer"] == BENCHMARK_DISCLAIMER

    # 2. Recall@10% should be 1.0 (both suspicious caught in top 2)
    assert report["recall_at_k"]["top_10pct (k=2)"] == 1.0
    assert report["precision_at_k"]["top_10pct (k=2)"] == 1.0

    # 3. Detection breakdown check
    assert report["scenario_detection"]["PEEL_CHAIN"]["detection_rate"] == 1.0
    assert report["scenario_detection"]["RAPID_DISPERSAL"]["detection_rate"] == 1.0

    # 4. Mann-Whitney U test presence
    assert report["mann_whitney_u"]["statistic"] is not None
