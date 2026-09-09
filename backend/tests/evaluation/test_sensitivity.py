"""Tests for Phase 12 bounded sensitivity analysis and operational hops <= 2 enforcement."""

import pytest
from sqlalchemy.orm import Session

from app.db.models.intelligence import InvestigativePriorityModel, InvestigativePriorityRunModel
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.sensitivity import SensitivityAnalyzer
from app.synthetic.schemas import GroundTruthRecord


def test_bounded_sensitivity_analyzer(clean_db: Session):
    """Test threshold sweeps, top-k sweeps, and strict hops <= 2 operational bounds."""
    from datetime import datetime, timezone

    run_model = InvestigativePriorityRunModel(
        pipeline_version="1.0.0",
        started_at=datetime.now(timezone.utc),
        input_scope={"test": True},
        parameters={},
        status="SUCCESS",
        total_entities_evaluated=4,
    )
    clean_db.add(run_model)
    clean_db.flush()

    entities = [
        ("tx_1", 85.0, "CRITICAL"),
        ("tx_2", 65.0, "HIGH"),
        ("tx_3", 55.0, "MEDIUM"),
        ("tx_4", 25.0, "LOW"),
    ]
    for idx, (entity_id, score, band) in enumerate(entities):
        p = InvestigativePriorityModel(
            priority_run_id=run_model.id,
            entity_type="TRANSACTION",
            entity_id=entity_id,
            priority_score=score,
            priority_band=band,
            priority_rank=idx + 1,
            confidence_score=0.85,
            confidence_band="HIGH",
            deterministic_priority_key=f"key_{entity_id}" + "0" * (64 - len(f"key_{entity_id}")),
        )
        clean_db.add(p)
    clean_db.commit()

    gt = GroundTruthLoader([
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_1",
            scenario_id="scenario_a",
            scenario_category="suspicious_like",
            behavioral_label="rapid_sequential_transfer",
            rationale="Test",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_2",
            scenario_id="scenario_b",
            scenario_category="suspicious_like",
            behavioral_label="fan_out",
            rationale="Test",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_3",
            scenario_id="scenario_c",
            scenario_category="benign",
            behavioral_label="retail",
            rationale="Test",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_4",
            scenario_id="scenario_d",
            scenario_category="benign",
            behavioral_label="mining",
            rationale="Test",
        ),
    ])

    analyzer = SensitivityAnalyzer(clean_db, gt)
    report = analyzer.run_full_sensitivity_sweep(priority_run_id=run_model.id)

    # 1. Verify threshold sweeps
    thresh_sweeps = report.parameter_sweeps.get("priority_threshold", [])
    assert len(thresh_sweeps) >= 4
    for sw in thresh_sweeps:
        assert 0.0 <= sw.parameter_value <= 100.0
        assert 0.0 <= sw.metrics.get("precision", 0.0) <= 1.0
        assert 0.0 <= sw.metrics.get("recall", 0.0) <= 1.0

    # 2. Verify top-k sweeps
    top_k_sweeps = report.parameter_sweeps.get("top_k_cutoff", [])
    assert len(top_k_sweeps) >= 3
    for sw in top_k_sweeps:
        assert sw.parameter_value > 0
        assert 0.0 <= sw.metrics.get("precision_at_k", 0.0) <= 1.0

    # 3. Verify graph depth sweeps: hops <= 2 are operational; hops > 2 are offline scalability
    op_hops = report.parameter_sweeps.get("graph_hops_operational", [])
    assert len(op_hops) >= 2
    for hop_item in op_hops:
        assert hop_item.parameter_value <= 2

    offline_hops = report.parameter_sweeps.get("graph_hops_offline_scalability", [])
    assert len(offline_hops) >= 2
    for hop_item in offline_hops:
        assert hop_item.parameter_value > 2
