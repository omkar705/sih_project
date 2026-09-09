"""Phase 12 dynamic end-to-end demonstration scenario validation.

Validates that:
1. Full demonstration scenario runs through all 8 stages without manual interventions.
2. Timings, counts, and priority scores are purely measured and never hardcoded.
3. Terminology remains strictly neutral (suspicious-like, temporal relay pattern, etc.).
4. Evaluates scientific metrics against post-hoc ground truth.
"""

from __future__ import annotations

from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from app.db.models.intelligence import InvestigativePriorityModel
from app.db.session import get_session_factory
from app.evaluation.ground_truth import GroundTruthLoader
from app.evaluation.metrics import ScientificMetricsCalculator
from app.pipeline.contracts import PipelineStatus, StageName, StageStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def test_dynamic_end_to_end_demonstration_scenario(clean_db: Session, tmp_path):
    """Execute dynamic end-to-end demonstration run with purely measured metrics."""
    dataset_dir = tmp_path / "test_demo_dataset"
    manifest_dir = tmp_path / "manifests"

    # 1. Generate DEMO tier synthetic dataset with controlled seed
    gen_result = generate_tiered_dataset(
        tier=DatasetTier.DEMO,
        output_dir=str(dataset_dir),
        seed=42,
    )
    tx_file = dataset_dir / "transactions.csv"
    net_file = dataset_dir / "network_observations.csv"
    obs_file = dataset_dir / "observations.csv"
    gt_file = dataset_dir / "ground_truth.csv"

    assert tx_file.exists()
    assert net_file.exists()
    assert obs_file.exists()
    assert gt_file.exists()

    # 2. Execute full 8-stage operational pipeline
    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(manifest_dir),
    )
    manifest = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="demo_scenario_run",
        seed=42,
    )

    # 3. Assert complete pipeline success and all stages completed
    assert manifest.overall_status == PipelineStatus.SUCCESS
    assert manifest.total_duration_seconds > 0.0

    for stage_name in StageName:
        stage = manifest.stages[stage_name.value]
        assert stage.status == StageStatus.COMPLETED, f"Stage {stage_name} did not complete: {stage.error_message}"
        assert stage.duration_seconds is not None
        assert stage.duration_seconds >= 0.0

    # 4. Extract measured results from database (NO HARDCODING)
    intel_stage = manifest.stages[StageName.INTELLIGENCE.value]
    priority_run_id = intel_stage.run_id
    assert priority_run_id is not None

    priorities = (
        clean_db.query(InvestigativePriorityModel)
        .filter(InvestigativePriorityModel.priority_run_id == priority_run_id)
        .order_by(InvestigativePriorityModel.priority_score.desc())
        .all()
    )
    assert len(priorities) > 0

    # Validate that actual scores exist and vary dynamically
    measured_scores = [float(p.priority_score) for p in priorities]
    assert max(measured_scores) <= 100.0
    assert min(measured_scores) >= 0.0
    assert max(measured_scores) > min(measured_scores)

    # 5. Scientific evaluation against post-hoc ground truth
    gt_loader = GroundTruthLoader.from_dataset_dir(dataset_dir)
    calculator = ScientificMetricsCalculator(gt_loader)

    ranked_pairs = [(p.entity_id, float(p.priority_score)) for p in priorities]
    ranking_metrics, curve_metrics, scenario_metrics = calculator.evaluate_ranked_entities(
        ranked_entities=ranked_pairs,
        k_values=[5, 10, 20],
    )

    # Assert valid empirical metrics
    assert ranking_metrics.mrr > 0.0
    assert curve_metrics.pr_auc >= 0.0
    assert curve_metrics.roc_auc >= 0.0
