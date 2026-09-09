"""Tests for precise, path-specific provenance traceability.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 3 & 12 Invariants:
- Direct transaction -> blockchain_transactions -> record_provenance.
- Network observation -> network_observations -> record_provenance.
- Unified observation -> unified_observations -> record_provenance.
- Cross-layer -> correlation_evidence_links -> record_provenance.
- Zero orphan findings.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import select

from app.db.models.evidence import RecordProvenanceModel
from app.temporal.schemas import TemporalAnalysisRequest
from app.temporal.service import TemporalIntelligenceService
from tests.temporal.conftest import seed_temporal_test_scenario


def test_provenance_traceability_all_paths(clean_db, db_session):
    """Verify that all generated temporal findings trace to actual persisted provenance records."""
    scenario = seed_temporal_test_scenario(db_session)
    service = TemporalIntelligenceService(db_session)

    req = TemporalAnalysisRequest(
        window_seconds=30.0,
        burst_threshold=2,
        velocity_rate_threshold=0.5,
        min_value_satoshis=100_000_000,
        analysis_version="1.0.0",
    )

    resp = service.execute_analysis(req)
    assert resp.status == "SUCCESS"
    assert resp.findings_count > 0

    # Query all provenance IDs in database
    prov_ids = set(
        str(r.id) for r in db_session.execute(select(RecordProvenanceModel)).scalars().all()
    )

    for f in resp.findings:
        # Invariant: No orphan findings (must have supporting provenance)
        assert len(f.supporting_provenance_ids) > 0, f"Finding {f.id} has no supporting provenance"
        for pid in f.supporting_provenance_ids:
            assert pid in prov_ids, f"Provenance ID {pid} in finding {f.id} does not exist in record_provenance"


def test_validator_detects_orphan_finding():
    """Verify that validator rejects any finding lacking supporting evidence records."""
    import uuid
    from app.temporal.models import EvidenceClass, TemporalFinding, TemporalFindingType
    from app.temporal.validation import validate_temporal_finding, TemporalValidationError

    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=uuid.uuid4(),
        finding_type=TemporalFindingType.ACTIVITY_BURST,
        entity_type="IP",
        entity_id="ip:192.0.2.1",
        window_start=datetime.now(timezone.utc),
        window_end=datetime.now(timezone.utc),
        event_count=2,
        elapsed_seconds=1.0,
        value_satoshis=None,
        supporting_transaction_ids=[],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=[],
        evidence_class=EvidenceClass.DERIVED,
        explanation="Orphan burst finding",
        parameters={},
        deterministic_finding_key="0" * 64,
    )

    with pytest.raises(TemporalValidationError, match="Orphan finding detected"):
        validate_temporal_finding(finding, "1.0.0")
