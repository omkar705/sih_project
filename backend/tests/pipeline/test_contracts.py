"""Tests for Phase 12 pipeline contracts and manifest schemas."""

from datetime import datetime, timezone
import json
import pytest

from app.pipeline.contracts import (
    PipelineRunManifest,
    PipelineStatus,
    StageContract,
    StageName,
    StageStatus,
)


def test_stage_contract_lifecycle():
    """Test stage contract state transitions and duration measurement."""
    stage = StageContract(stage_name=StageName.INGESTION_AND_VALIDATION)
    assert stage.status == StageStatus.PENDING
    assert stage.duration_seconds == 0.0

    stage.mark_running()
    assert stage.status == StageStatus.RUNNING
    assert stage.start_time is not None

    stage.mark_completed(
        run_id="run-123",
        output_scope={"status": "OK"},
        record_counts={"records": 42},
        result_hash="abcd1234hash",
    )
    assert stage.status == StageStatus.COMPLETED
    assert stage.end_time is not None
    assert stage.run_id == "run-123"
    assert stage.record_counts["records"] == 42
    assert stage.result_hash == "abcd1234hash"
    assert stage.duration_seconds >= 0.0


def test_stage_contract_failure():
    """Test stage failure diagnostics recording."""
    stage = StageContract(stage_name=StageName.CORRELATION)
    stage.mark_running()

    err = ValueError("Invalid correlation window parameter")
    stage.mark_failed(err, run_id="failed-run-456")

    assert stage.status == StageStatus.FAILED
    assert stage.error_diagnostics is not None
    assert stage.error_diagnostics["error_type"] == "ValueError"
    assert "Invalid correlation window parameter" in stage.error_diagnostics["error_message"]


def test_stage_contract_skipped():
    """Test skipping downstream stage."""
    stage = StageContract(stage_name=StageName.ML)
    stage.mark_skipped("Upstream failure in Stage 6 Features")

    assert stage.status == StageStatus.SKIPPED
    assert "Upstream failure" in stage.error_diagnostics["skip_reason"]


def test_pipeline_run_manifest_finalize():
    """Test composite pipeline status determination."""
    m = PipelineRunManifest(
        dataset_name="test_dataset",
        dataset_hash="hash_xyz",
        start_time=datetime.now(timezone.utc),
    )

    s1 = StageContract(stage_name=StageName.INGESTION_AND_VALIDATION)
    s1.status = StageStatus.COMPLETED
    s2 = StageContract(stage_name=StageName.PERSISTENCE)
    s2.status = StageStatus.COMPLETED

    m.stages = {
        s1.stage_name.value: s1,
        s2.stage_name.value: s2,
    }
    m.finalize()
    assert m.overall_status == PipelineStatus.SUCCESS

    # Partial failure
    s3 = StageContract(stage_name=StageName.CORRELATION)
    s3.status = StageStatus.FAILED
    m.stages[s3.stage_name.value] = s3
    m.finalize()
    assert m.overall_status == PipelineStatus.PARTIAL_FAILURE

    # Serialization test
    dumped = m.model_dump_json()
    loaded = PipelineRunManifest(**json.loads(dumped))
    assert loaded.pipeline_run_id == m.pipeline_run_id
    assert loaded.overall_status == PipelineStatus.PARTIAL_FAILURE
