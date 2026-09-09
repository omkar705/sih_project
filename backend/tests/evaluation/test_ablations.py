"""Unit and integration tests for Phase 12 evaluation-only signal family ablations."""

import pytest
from sqlalchemy.orm import Session

from app.db.models.intelligence import InvestigativePriorityModel, InvestigativePriorityRunModel
from app.db.session import get_session_factory
from app.evaluation.ablations import AblationStudyRunner
from app.evaluation.ground_truth import GroundTruthLoader
from app.synthetic.schemas import GroundTruthRecord


def test_ablation_study_runner(clean_db: Session):
    """Test ablation study execution and verify Phase 9 production immutability."""
    from datetime import datetime, timezone

    # Seed a priority run and priority records
    run_model = InvestigativePriorityRunModel(
        pipeline_version="1.0.0",
        started_at=datetime.now(timezone.utc),
        input_scope={"test": True},
        parameters={},
        status="SUCCESS",
        total_entities_evaluated=2,
    )
    clean_db.add(run_model)
    clean_db.flush()

    p1 = InvestigativePriorityModel(
        priority_run_id=run_model.id,
        entity_type="TRANSACTION",
        entity_id="tx_1",
        priority_score=85.50,
        priority_band="CRITICAL",
        priority_rank=1,
        confidence_score=0.90,
        confidence_band="HIGH",
        deterministic_priority_key="key_tx_1" + "0" * 56,
    )
    p2 = InvestigativePriorityModel(
        priority_run_id=run_model.id,
        entity_type="TRANSACTION",
        entity_id="tx_2",
        priority_score=35.00,
        priority_band="LOW",
        priority_rank=2,
        confidence_score=0.60,
        confidence_band="MEDIUM",
        deterministic_priority_key="key_tx_2" + "0" * 56,
    )
    clean_db.add_all([p1, p2])
    clean_db.commit()

    # Ground truth: tx_1 is suspicious-like, tx_2 is benign
    gt = GroundTruthLoader([
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_1",
            scenario_id="burst_activity",
            scenario_category="suspicious_like",
            behavioral_label="velocity_burst",
            rationale="Test",
        ),
        GroundTruthRecord(
            entity_type="transaction",
            entity_id="tx_2",
            scenario_id="normal_low_frequency",
            scenario_category="benign",
            behavioral_label="standard_payment",
            rationale="Test",
        ),
    ])

    runner = AblationStudyRunner(clean_db, gt)
    report = runner.run_ablation_study(priority_run_id=run_model.id)

    # 1. Verify Report Structure
    assert report.full_signal_metrics.configuration_name == "FULL_SIGNAL_SET"
    assert len(report.ablations) == 4
    ablation_names = [a.configuration_name for a in report.ablations]
    assert "ABLATION_ML_ONLY" in ablation_names
    assert "ABLATION_TEMPORAL_GRAPH" in ablation_names
    assert "ABLATION_CORRELATION_BEHAVIORAL" in ablation_names
    assert "ABLATION_NO_CROSS_LAYER" in ablation_names

    # 2. Verify Methodology Statement
    assert "Synthetic benchmark evaluation ranking" in report.methodology_statement
    assert "Not Phase 9 production priority score" in report.methodology_statement

    # 3. Verify Phase 9 Production Immutability
    refreshed_p1 = clean_db.query(InvestigativePriorityModel).filter_by(id=p1.id).one()
    assert float(refreshed_p1.priority_score) == 85.50
    refreshed_p2 = clean_db.query(InvestigativePriorityModel).filter_by(id=p2.id).one()
    assert float(refreshed_p2.priority_score) == 35.00
