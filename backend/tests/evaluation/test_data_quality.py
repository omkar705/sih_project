"""Tests for Phase 12 12-point forensic data quality and integrity validator."""

from unittest.mock import MagicMock
import pytest
from sqlalchemy.orm import Session

from app.db.session import get_session_factory
from app.evaluation.data_quality import DataQualityValidator
from app.pipeline.contracts import PipelineStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def test_data_quality_validator_clean_state(clean_db: Session, tmp_path):
    """Test 12-point data quality validator on actual populated pipeline execution."""
    dataset_dir = tmp_path / "dataset"
    generate_tiered_dataset(
        tier=DatasetTier.SMALL,
        output_dir=str(dataset_dir),
        seed=42,
    )
    input_files = [
        dataset_dir / "transactions.csv",
        dataset_dir / "transaction_inputs.csv",
        dataset_dir / "transaction_outputs.csv",
        dataset_dir / "network_observations.csv",
        dataset_dir / "observations.csv",
        dataset_dir / "addresses.csv",
    ]

    orchestrator = PipelineOrchestrator(
        session_factory=get_session_factory(),
        manifest_dir=str(tmp_path / "manifests"),
    )
    manifest = orchestrator.run_pipeline(
        input_files=input_files,
        dataset_name="data_quality_test",
        seed=42,
    )
    assert manifest.overall_status == PipelineStatus.SUCCESS

    validator = DataQualityValidator(clean_db)
    report = validator.run_all_checks()
    failed_checks = {k: v for k, v in report.check_results.items() if not v["passed"]}
    print("FAILED CHECKS:", failed_checks)
    assert report.all_passed is True
    assert report.checks_passed == 12
    assert report.checks_failed == 0


def test_data_quality_detects_negative_satoshis():
    """Test validator catches impossible negative satoshi values when detected."""
    mock_session = MagicMock()
    # Mock query scalar to return 2 negative records found
    mock_session.query.return_value.filter.return_value.scalar.return_value = 2

    validator = DataQualityValidator(mock_session)
    passed, details = validator.check_no_negative_satoshis()
    assert passed is False
    assert details["negative_outputs"] == 2
