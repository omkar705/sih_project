"""Phase 12 Failure, Recovery, Quarantine, and Idempotency Tests.

Validates that:
1. Malformed raw input records are caught by Phase 2 validation/quarantine without crashing.
2. Downstream stages are marked SKIPPED when an upstream stage fails.
3. Ingestion/Persistence idempotency is preserved across repeated runs.
"""

from __future__ import annotations

from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from app.db.session import get_session_factory
from app.pipeline.contracts import PipelineStatus, StageName, StageStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def test_malformed_input_quarantine_handling(clean_db: Session, tmp_path):
    """Verify that malformed records are quarantined in Phase 2 without halting pipeline."""
    dataset_dir = tmp_path / "dataset"
    manifest_dir = tmp_path / "manifests"

    generate_tiered_dataset(
        tier=DatasetTier.SMALL,
        output_dir=str(dataset_dir),
        seed=42,
    )

    tx_file = dataset_dir / "transactions.csv"
    net_file = dataset_dir / "network_observations.csv"
    obs_file = dataset_dir / "observations.csv"

    # Inject one malformed line into transactions.csv
    with open(tx_file, "a", encoding="utf-8") as f:
        f.write("invalid_short_txid,not_a_number,0,100,50,0,0,1,1,1600000000\n")

    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(manifest_dir),
    )
    manifest = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="quarantine_test",
        seed=42,
    )

    # Ingestion stage should succeed and record quarantine counts
    s1 = manifest.stages[StageName.INGESTION_AND_VALIDATION.value]
    assert s1.status == StageStatus.COMPLETED
    assert s1.record_counts.get("quarantined_records", 0) >= 1

    # Pipeline overall should continue and complete successfully on valid portion
    assert manifest.overall_status == PipelineStatus.SUCCESS


def test_staged_failure_marks_downstream_skipped(clean_db: Session, monkeypatch, tmp_path):
    """Verify that if an upstream stage fails, downstream stages are aborted and marked SKIPPED."""
    dataset_dir = tmp_path / "dataset"
    manifest_dir = tmp_path / "manifests"

    generate_tiered_dataset(
        tier=DatasetTier.SMALL,
        output_dir=str(dataset_dir),
        seed=42,
    )

    tx_file = dataset_dir / "transactions.csv"
    net_file = dataset_dir / "network_observations.csv"
    obs_file = dataset_dir / "observations.csv"

    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(manifest_dir),
    )

    # Monkeypatch CorrelationEngineService.run_correlation to raise an intentional error
    from app.correlation.service import CorrelationEngineService

    def mock_fail_correlation(*args, **kwargs):
        raise RuntimeError("Simulated upstream correlation infrastructure failure")

    monkeypatch.setattr(CorrelationEngineService, "run_correlation", mock_fail_correlation)

    manifest = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="staged_failure_test",
        seed=42,
    )

    assert manifest.overall_status == PipelineStatus.PARTIAL_FAILURE
    assert manifest.stages[StageName.CORRELATION.value].status == StageStatus.FAILED
    assert manifest.stages[StageName.GRAPH.value].status == StageStatus.SKIPPED
    assert manifest.stages[StageName.TEMPORAL.value].status == StageStatus.SKIPPED
    assert manifest.stages[StageName.FEATURES.value].status == StageStatus.SKIPPED
    assert manifest.stages[StageName.ML.value].status == StageStatus.SKIPPED
    assert manifest.stages[StageName.INTELLIGENCE.value].status == StageStatus.SKIPPED


def test_persistence_idempotency_on_repeated_runs(clean_db: Session, tmp_path):
    """Verify that running pipeline ingestion twice on identical raw inputs maintains idempotency."""
    dataset_dir = tmp_path / "dataset"
    manifest_dir = tmp_path / "manifests"

    generate_tiered_dataset(
        tier=DatasetTier.SMALL,
        output_dir=str(dataset_dir),
        seed=42,
    )

    tx_file = dataset_dir / "transactions.csv"
    net_file = dataset_dir / "network_observations.csv"
    obs_file = dataset_dir / "observations.csv"

    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(manifest_dir),
    )

    manifest1 = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="idempotency_run_1",
        seed=42,
    )
    assert manifest1.overall_status == PipelineStatus.SUCCESS

    # Run second time with identical data
    manifest2 = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="idempotency_run_2",
        seed=42,
    )
    assert manifest2.overall_status == PipelineStatus.SUCCESS

    # Second run persistence stage should report duplicate counts or 0 new valid records
    s2_run2 = manifest2.stages[StageName.PERSISTENCE.value]
    assert s2_run2.status == StageStatus.COMPLETED
    assert s2_run2.record_counts.get("duplicate", 0) > 0 or s2_run2.record_counts.get("valid", 0) == 0
