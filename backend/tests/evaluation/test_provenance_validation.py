"""Tests for Phase 12 deep custody chain and provenance validator."""

from datetime import datetime, timezone
from pathlib import Path
import pytest
from sqlalchemy.orm import Session

from app.db.session import get_session_factory
from app.evaluation.provenance_validator import ProvenanceValidator
from app.evaluation.schemas import ProvenanceAuditReport
from app.pipeline.contracts import PipelineStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def test_provenance_validator_unbroken_chain(clean_db: Session, tmp_path):
    """Verify that complete unbroken custody chains pass audit across all stages."""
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
    manifest = orchestrator.run_pipeline(
        input_files=[tx_file, net_file, obs_file],
        dataset_name="provenance_audit_test",
        seed=42,
    )
    assert manifest.overall_status == PipelineStatus.SUCCESS

    validator = ProvenanceValidator(clean_db)
    report = validator.audit_provenance_chains()

    assert isinstance(report, ProvenanceAuditReport)
    assert report.chains_verified == 6

    # Verify transaction custody chain item
    tx_chain = next(r for r in report.results if r.entity_type == "TRANSACTION")
    assert tx_chain.source_record_linked is True
    assert tx_chain.record_provenance_linked is True
    assert tx_chain.ingestion_run_linked is True
    assert tx_chain.chain_intact is True
