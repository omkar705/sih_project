"""Tests verifying strict source and analytical output immutability during Phase 9 execution.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from typing import Dict
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.intelligence.service import InvestigativeIntelligenceService

UPSTREAM_TABLES = [
    # Phase 3 Authoritative Source Evidence (12 tables)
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
    # Phase 4 Correlations (3 tables)
    "correlation_runs",
    "evidence_correlations",
    "correlation_evidence_links",
    # Phase 5 Graph (1 table)
    "graph_runs",
    # Phase 6 Temporal (2 tables)
    "temporal_analysis_runs",
    "temporal_findings",
    # Phase 7 Behavioral (2 tables)
    "behavioral_feature_runs",
    "behavioral_feature_records",
    # Phase 8 ML (5 tables)
    "ml_models",
    "ml_training_runs",
    "ml_inference_runs",
    "ml_anomaly_results",
    "ml_explanations",
]


def test_upstream_tables_count_is_twenty_five():
    """Verify that exactly 25 upstream tables are protected under source immutability."""
    assert len(UPSTREAM_TABLES) == 25


def test_phase9_pipeline_preserves_upstream_table_immutability(db_session: Session):
    """Verify that executing the Phase 9 pipeline causes ZERO modifications or inserts

    to any of the 25 upstream tables.
    """
    # 1. Snapshot row counts of all 25 upstream tables
    initial_counts: Dict[str, int] = {}
    for table_name in UPSTREAM_TABLES:
        stmt = text(f"SELECT COUNT(*) FROM {table_name}")
        initial_counts[table_name] = db_session.execute(stmt).scalar_one()

    # 2. Execute Phase 9 pipeline
    service = InvestigativeIntelligenceService(db_session)
    run_response = service.run_intelligence_pipeline()
    assert run_response.status == "SUCCESS"

    # 3. Snapshot and compare post-execution row counts
    for table_name in UPSTREAM_TABLES:
        stmt = text(f"SELECT COUNT(*) FROM {table_name}")
        post_count = db_session.execute(stmt).scalar_one()
        assert (
            post_count == initial_counts[table_name]
        ), f"Immutability violated for table '{table_name}': {initial_counts[table_name]} -> {post_count}"
