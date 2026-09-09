"""Shared fixtures for Phase 12 evaluation tests."""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_session_factory


@pytest.fixture(scope="function")
def db_session():
    """Create managed test session."""
    session_factory = get_session_factory()
    session = session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def clean_db(db_session: Session):
    """Clean all tables before test execution."""
    tables = [
        "case_activity_events",
        "case_actions",
        "case_notes",
        "case_evidence_references",
        "case_finding_references",
        "case_entity_references",
        "investigation_cases",
        "investigative_signals",
        "investigative_explanations",
        "investigative_priorities",
        "investigative_priority_runs",
        "ml_explanations",
        "ml_anomaly_results",
        "ml_inference_runs",
        "ml_training_runs",
        "ml_models",
        "behavioral_feature_records",
        "behavioral_feature_runs",
        "temporal_findings",
        "temporal_analysis_runs",
        "graph_runs",
        "correlation_evidence_links",
        "evidence_correlations",
        "correlation_runs",
        "address_transactions",
        "transaction_inputs",
        "transaction_outputs",
        "blockchain_transactions",
        "network_observations",
        "unified_observations",
        "blockchain_addresses",
        "quarantined_records",
        "evidence_conflicts",
        "record_provenance",
        "ingestion_runs",
        "evidence_files",
    ]
    for tbl in tables:
        try:
            db_session.execute(text(f"TRUNCATE TABLE {tbl} CASCADE;"))
        except Exception:
            pass
    db_session.commit()
    yield db_session
