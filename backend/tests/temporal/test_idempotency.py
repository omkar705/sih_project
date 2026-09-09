"""Tests for idempotency and multi-run finding retention.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 1 & 12 Invariants:
- Repeated analysis with identical evidence/parameters produces identical logical findings and result hash.
- Multiple analysis runs cleanly retain the same logical finding key without database conflict.
- Run-scoped uniqueness: UNIQUE (analysis_run_id, deterministic_finding_key).
- Zero silent deletion of historical runs or findings.
"""

from datetime import datetime, timezone
import uuid
import pytest
from sqlalchemy import select

from app.db.models.temporal import TemporalAnalysisRunModel, TemporalFindingModel
from app.temporal.schemas import TemporalAnalysisRequest
from app.temporal.service import TemporalIntelligenceService
from tests.temporal.conftest import seed_temporal_test_scenario


def test_idempotent_repeated_analysis_runs(clean_db, db_session):
    """Verify that repeated analysis creates separate runs with identical finding keys and result hashes."""
    scenario = seed_temporal_test_scenario(db_session)
    base_time = scenario["base_time"]

    service = TemporalIntelligenceService(db_session)
    req = TemporalAnalysisRequest(
        window_seconds=30.0,
        burst_threshold=2,
        velocity_rate_threshold=0.5,
        min_value_satoshis=100_000_000,
        analysis_version="1.0.0",
    )

    # Execution 1
    resp1 = service.execute_analysis(req)
    assert resp1.status == "SUCCESS"
    assert resp1.findings_count > 0
    hash1 = resp1.canonical_result_hash

    # Execution 2 (Identical evidence, parameters, and version)
    resp2 = service.execute_analysis(req)
    assert resp2.status == "SUCCESS"
    assert resp2.findings_count == resp1.findings_count
    hash2 = resp2.canonical_result_hash

    # Result hashes must be identical
    assert hash1 == hash2

    # Verify both runs cleanly coexist in database
    runs = db_session.execute(select(TemporalAnalysisRunModel)).scalars().all()
    assert len(runs) == 2
    assert runs[0].id != runs[1].id
    assert runs[0].canonical_result_hash == runs[1].canonical_result_hash

    # Verify findings for each run have identical finding keys without collision
    f_run1 = db_session.execute(
        select(TemporalFindingModel).where(TemporalFindingModel.analysis_run_id == resp1.run_id)
    ).scalars().all()
    f_run2 = db_session.execute(
        select(TemporalFindingModel).where(TemporalFindingModel.analysis_run_id == resp2.run_id)
    ).scalars().all()

    assert len(f_run1) == len(f_run2)
    keys_run1 = sorted(f.deterministic_finding_key for f in f_run1)
    keys_run2 = sorted(f.deterministic_finding_key for f in f_run2)
    assert keys_run1 == keys_run2


def test_intra_run_duplicate_constraint(clean_db, db_session):
    """Verify that inserting duplicate finding key within SAME run is blocked by database constraint."""
    run_id = uuid.uuid4()
    run = TemporalAnalysisRunModel(
        id=run_id,
        analysis_version="1.0.0",
        started_at=datetime.now(timezone.utc),
        status="RUNNING",
    )
    db_session.add(run)
    db_session.flush()

    key = "f" * 64
    f1 = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=run_id,
        finding_type="ACTIVITY_BURST",
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        event_count=2,
        elapsed_seconds=1.0,
        evidence_class="DERIVED",
        explanation="Test finding 1",
        parameters={},
        deterministic_finding_key=key,
    )
    db_session.add(f1)
    db_session.flush()

    # Attempt inserting identical key under same run_id
    f2 = TemporalFindingModel(
        id=uuid.uuid4(),
        analysis_run_id=run_id,
        finding_type="ACTIVITY_BURST",
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        event_count=2,
        elapsed_seconds=1.0,
        evidence_class="DERIVED",
        explanation="Test finding 2",
        parameters={},
        deterministic_finding_key=key,
    )
    db_session.add(f2)

    with pytest.raises(Exception) as exc_info:
        db_session.flush()
    assert "uq_temporal_findings_run_key" in str(exc_info.value)
