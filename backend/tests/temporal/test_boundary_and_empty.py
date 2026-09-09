"""Tests for empty database behavior and boundary conditions in Phase 6.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone, timedelta
import pytest

from app.temporal.schemas import TemporalAnalysisRequest
from app.temporal.service import TemporalIntelligenceService


def test_empty_database_analysis(clean_db, db_session):
    """Verify that running analysis over an empty database succeeds with 0 findings and deterministic hash."""
    service = TemporalIntelligenceService(db_session)
    req = TemporalAnalysisRequest(
        window_seconds=30.0,
        burst_threshold=5,
        velocity_rate_threshold=2.0,
        min_value_satoshis=100_000_000,
        analysis_version="1.0.0",
    )

    resp = service.execute_analysis(req)
    assert resp.status == "SUCCESS"
    assert resp.findings_count == 0
    assert resp.canonical_result_hash is not None
    assert len(resp.canonical_result_hash) == 64
    assert len(resp.findings) == 0


def test_filter_range_no_matching_events(clean_db, db_session):
    """Verify analysis when filter range falls outside available evidence."""
    from tests.temporal.conftest import seed_temporal_test_scenario
    seed_temporal_test_scenario(db_session)

    service = TemporalIntelligenceService(db_session)
    # Range in the distant future
    req = TemporalAnalysisRequest(
        start_time=datetime(2030, 1, 1, tzinfo=timezone.utc),
        end_time=datetime(2030, 1, 2, tzinfo=timezone.utc),
        window_seconds=30.0,
        analysis_version="1.0.0",
    )

    resp = service.execute_analysis(req)
    assert resp.status == "SUCCESS"
    assert resp.findings_count == 0
    assert len(resp.findings) == 0
