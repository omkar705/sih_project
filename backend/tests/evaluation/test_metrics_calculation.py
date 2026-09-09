"""Mathematical unit tests for Phase 12 scientific metrics calculator.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import math
import pytest

from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.synthetic.schemas import GroundTruthRecord


@pytest.fixture
def mock_ground_truth():
    """Create controlled ground truth with 4 suspicious-like and 4 benign entities across 2 scenarios."""
    records = [
        # Scenario 1: suspicious_burst
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_suspicious_1",
            scenario_id="burst_activity",
            scenario_category="suspicious_like",
            behavioral_label="velocity_burst",
            rationale="Test burst",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_suspicious_2",
            scenario_id="burst_activity",
            scenario_category="suspicious_like",
            behavioral_label="velocity_burst",
            rationale="Test burst",
        ),
        # Scenario 2: suspicious_multihop
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_suspicious_3",
            scenario_id="rapid_multihop",
            scenario_category="suspicious_like",
            behavioral_label="multihop_step_1",
            rationale="Test multihop",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_suspicious_4",
            scenario_id="rapid_multihop",
            scenario_category="suspicious_like",
            behavioral_label="multihop_step_2",
            rationale="Test multihop",
        ),
        # Benign entities
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_benign_1",
            scenario_id="normal_low_frequency",
            scenario_category="benign",
            behavioral_label="standard_payment",
            rationale="Test benign",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_benign_2",
            scenario_id="normal_low_frequency",
            scenario_category="benign",
            behavioral_label="standard_payment",
            rationale="Test benign",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_benign_3",
            scenario_id="normal_low_frequency",
            scenario_category="benign",
            behavioral_label="standard_payment",
            rationale="Test benign",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_benign_4",
            scenario_id="normal_low_frequency",
            scenario_category="benign",
            behavioral_label="standard_payment",
            rationale="Test benign",
        ),
    ]
    return GroundTruthLoader(records)


def test_perfect_ranking(mock_ground_truth):
    """Test metrics when all 4 suspicious entities appear in top 4."""
    ranked = [
        ("tx_suspicious_1", 95.0),
        ("tx_suspicious_2", 90.0),
        ("tx_suspicious_3", 85.0),
        ("tx_suspicious_4", 80.0),
        ("tx_benign_1", 40.0),
        ("tx_benign_2", 30.0),
        ("tx_benign_3", 20.0),
        ("tx_benign_4", 10.0),
    ]

    calc = ScientificMetricsCalculator(mock_ground_truth)
    rm, cm, sm = calc.evaluate_ranked_entities(ranked, k_values=[2, 4, 8])

    # Precision@2 = 2/2 = 1.0; Precision@4 = 4/4 = 1.0; Precision@8 = 4/8 = 0.5
    assert rm.precision_at_k[2] == 1.0
    assert rm.precision_at_k[4] == 1.0
    assert rm.precision_at_k[8] == 0.5

    # Recall@2 = 2/4 = 0.5; Recall@4 = 4/4 = 1.0; Recall@8 = 4/4 = 1.0
    assert rm.recall_at_k[2] == 0.5
    assert rm.recall_at_k[4] == 1.0
    assert rm.recall_at_k[8] == 1.0

    # Top-K Yield
    assert rm.top_k_yield[2] == 2
    assert rm.top_k_yield[4] == 4
    assert rm.top_k_yield[8] == 4

    # MRR: first hit is at rank 1 -> 1.0
    assert rm.mrr == 1.0

    # NDCG@4 should be 1.0 (ideal ranking)
    assert rm.ndcg_at_k[4] == 1.0

    # Curve metrics: perfect ranking should have high PR-AUC and ROC-AUC
    assert cm.pr_auc > 0.9
    assert cm.roc_auc == 1.0

    # Scenario coverage
    assert sm.total_suspicious_scenarios == 2
    assert sm.scenarios_covered_in_top_20 == 2
    assert sm.scenario_coverage_ratio == 1.0


def test_inverted_ranking(mock_ground_truth):
    """Test metrics when all benign entities appear before suspicious entities."""
    ranked = [
        ("tx_benign_1", 90.0),
        ("tx_benign_2", 80.0),
        ("tx_benign_3", 70.0),
        ("tx_benign_4", 60.0),
        ("tx_suspicious_1", 40.0),
        ("tx_suspicious_2", 30.0),
        ("tx_suspicious_3", 20.0),
        ("tx_suspicious_4", 10.0),
    ]

    calc = ScientificMetricsCalculator(mock_ground_truth)
    rm, cm, sm = calc.evaluate_ranked_entities(ranked, k_values=[2, 4, 8])

    assert rm.precision_at_k[2] == 0.0
    assert rm.precision_at_k[4] == 0.0
    assert rm.precision_at_k[8] == 0.5

    # MRR: first positive is at rank 5 -> 1/5 = 0.20
    assert rm.mrr == 0.20
    assert rm.top_k_yield[4] == 0


def test_deterministic_tie_breaking(mock_ground_truth):
    """Test that equal scores are sorted deterministically by entity_id ascending."""
    ranked = [
        ("tx_suspicious_2", 80.0),
        ("tx_suspicious_1", 80.0),
        ("tx_benign_2", 80.0),
        ("tx_benign_1", 80.0),
    ]

    calc = ScientificMetricsCalculator(mock_ground_truth)
    rm, _, _ = calc.evaluate_ranked_entities(ranked, k_values=[2])

    # Sorted order should be tx_benign_1, tx_benign_2, tx_suspicious_1, tx_suspicious_2
    # At K=2, top 2 are both benign -> Precision@2 == 0.0
    assert rm.precision_at_k[2] == 0.0


def test_unannotated_entities_treated_as_negative(mock_ground_truth):
    """Test that unannotated background entities are conservatively treated as non-suspicious."""
    ranked = [
        ("unannotated_background_tx_1", 99.0),
        ("unannotated_background_tx_2", 98.0),
        ("tx_suspicious_1", 50.0),
    ]

    calc = ScientificMetricsCalculator(mock_ground_truth)
    rm, _, _ = calc.evaluate_ranked_entities(ranked, k_values=[2])

    # Neither unannotated is suspicious
    assert rm.precision_at_k[2] == 0.0
    assert rm.mrr == round(1.0 / 3.0, 4)
