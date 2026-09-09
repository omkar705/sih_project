"""Integration test for Phase 12 PipelineOrchestrator executing all 8 stages."""

import os
from pathlib import Path
import pytest

from app.db.session import get_session_factory
from app.pipeline.contracts import PipelineStatus, StageName, StageStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def test_pipeline_orchestrator_end_to_end(clean_db, tmp_path):
    """Execute complete 8-stage pipeline on small tiered synthetic dataset."""
    dataset_dir = tmp_path / "test_dataset"
    manifest_dir = tmp_path / "manifests"

    # 1. Generate small tiered dataset
    gen_result = generate_tiered_dataset(
        tier=DatasetTier.SMALL,
        output_dir=str(dataset_dir),
        seed=42,
    )
    assert Path(gen_result["output_dir"]).exists()

    # Locate generated evidence files
    tx_file = dataset_dir / "transactions.csv"
    net_file = dataset_dir / "network_observations.csv"
    obs_file = dataset_dir / "observations.csv"
    assert tx_file.exists()
    assert net_file.exists()
    assert obs_file.exists()

    # 2. Run Pipeline Orchestrator
    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(manifest_dir),
    )

    manifest = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="ci_small_tiered",
        seed=42,
    )

    # 3. Verify Manifest Integrity
    assert manifest.overall_status == PipelineStatus.SUCCESS
    assert manifest.total_duration_seconds > 0.0
    assert len(manifest.stages) == 8

    # Verify each stage completed
    for stage_name, stage_contract in manifest.stages.items():
        assert stage_contract.status == StageStatus.COMPLETED, f"Stage {stage_name} failed: {stage_contract.error_diagnostics}"
        assert stage_contract.duration_seconds >= 0.0
        assert stage_contract.run_id is not None

    # Verify stage-specific metrics
    ing_stage = manifest.stages[StageName.INGESTION_AND_VALIDATION.value]
    assert ing_stage.record_counts["valid_records"] > 0

    pers_stage = manifest.stages[StageName.PERSISTENCE.value]
    assert pers_stage.record_counts["persisted_valid"] > 0

    graph_stage = manifest.stages[StageName.GRAPH.value]
    assert graph_stage.record_counts["total_nodes"] > 0
    assert graph_stage.result_hash is not None

    temp_stage = manifest.stages[StageName.TEMPORAL.value]
    assert "findings_count" in temp_stage.record_counts

    feat_stage = manifest.stages[StageName.FEATURES.value]
    assert feat_stage.record_counts["total_records"] > 0

    ml_stage = manifest.stages[StageName.ML.value]
    assert ml_stage.record_counts["entities_evaluated"] > 0

    intel_stage = manifest.stages[StageName.INTELLIGENCE.value]
    assert intel_stage.record_counts["priorities_evaluated"] > 0

    # 4. Verify manifest file was written to disk
    manifest_file = manifest_dir / f"{manifest.pipeline_run_id}.json"
    assert manifest_file.exists()
