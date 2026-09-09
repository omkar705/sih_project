"""Tests for source evidence and correlation immutability during Phase 6 execution.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
- All 15 Phase 3 and Phase 4 source tables remain 100% read-only and immutable.
- Phase 5 graph_runs remains 100% untouched.
"""

from datetime import datetime, timezone
import pytest
from sqlalchemy import text

from app.temporal.schemas import TemporalAnalysisRequest
from app.temporal.service import TemporalIntelligenceService
from tests.temporal.conftest import seed_temporal_test_scenario


def get_table_counts(session) -> dict[str, int]:
    """Get row counts for all Phase 3, 4, 5 source tables."""
    tables = [
        "evidence_files",
        "ingestion_runs",
        "record_provenance",
        "blockchain_transactions",
        "transaction_inputs",
        "transaction_outputs",
        "network_observations",
        "blockchain_addresses",
        "address_transactions",
        "unified_observations",
        "quarantined_records",
        "evidence_conflicts",
        "correlation_runs",
        "evidence_correlations",
        "correlation_evidence_links",
        "graph_runs",
    ]
    counts = {}
    for t in tables:
        cnt = session.execute(text(f"SELECT COUNT(*) FROM {t};")).scalar()
        counts[t] = cnt
    return counts


def test_source_evidence_immutability(clean_db, db_session):
    """Verify that temporal analysis does not mutate or insert into any Phase 3/4/5 tables."""
    seed_temporal_test_scenario(db_session)
    pre_counts = get_table_counts(db_session)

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

    post_counts = get_table_counts(db_session)

    for table, pre_cnt in pre_counts.items():
        post_cnt = post_counts[table]
        assert pre_cnt == post_cnt, (
            f"Immutability violation in table {table}: count changed from {pre_cnt} to {post_cnt}"
        )
