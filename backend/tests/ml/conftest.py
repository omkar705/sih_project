"""Test fixtures and mock feature generators for Phase 8 AI/ML Engine test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
from typing import Any
import pytest
from sqlalchemy.orm import Session

from app.db.models.feature import BehavioralFeatureRecordModel, BehavioralFeatureRunModel
from app.db.session import get_engine
from app.feature.definitions import FeatureRegistry
from app.feature.models import FeatureEntityType
from app.ml.models import MLEntityScope


@pytest.fixture(scope="session")
def db_session_factory():
    """Create a database session factory bound to the PostgreSQL test engine."""
    from sqlalchemy.orm import sessionmaker
    engine = get_engine()
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)


@pytest.fixture
def db_session(db_session_factory):
    """Provide a transactional database session for tests."""
    session = db_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


def generate_mock_feature_record(
    entity_scope: MLEntityScope,
    entity_id: str,
    feature_run_id: uuid.UUID,
    values_override: dict[str, Any] | None = None,
    provenance_ids: list[int] | None = None,
) -> BehavioralFeatureRecordModel:
    """Generate an in-memory or persistable BehavioralFeatureRecordModel with valid closed registry features."""
    f_scope = FeatureEntityType(entity_scope.value)
    defs = FeatureRegistry.get_definitions(f_scope)

    feature_values: dict[str, Any] = {}
    for f in defs:
        # Assign plausible default values
        if "satoshis" in f.name:
            feature_values[f.name] = 100000000  # 1 BTC
        elif "count" in f.name or "degree" in f.name:
            feature_values[f.name] = 5
        elif "ratio" in f.name:
            feature_values[f.name] = 1.0
        elif "duration" in f.name:
            feature_values[f.name] = 3600.0
        elif "interval" in f.name:
            feature_values[f.name] = 60.0
        else:
            feature_values[f.name] = 0

    if values_override:
        feature_values.update(values_override)

    rec_id = uuid.uuid4()
    prov_ids = provenance_ids if provenance_ids is not None else [101, 102]

    return BehavioralFeatureRecordModel(
        id=rec_id,
        feature_run_id=feature_run_id,
        entity_type=entity_scope.value,
        entity_id=entity_id,
        feature_set_version="1.0.0",
        activity_count=10,
        total_satoshis=feature_values.get("raw_total_output_satoshis", 100000000),
        graph_degree=5,
        temporal_burst_count=feature_values.get("raw_temporal_burst_count", 0),
        motif_count=0,
        correlation_count=1,
        feature_values=feature_values,
        supporting_transaction_ids=[],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_address_ids=[],
        supporting_correlation_ids=[],
        supporting_temporal_finding_ids=[],
        supporting_provenance_ids=prov_ids,
        deterministic_feature_key=f"mock_key_{entity_id}",
    )


def create_mock_feature_run(session: Session) -> BehavioralFeatureRunModel:
    """Create and commit a mock Phase 7 feature run to PostgreSQL for tests."""
    run_id = uuid.uuid4()
    from datetime import datetime, timezone
    run_record = BehavioralFeatureRunModel(
        id=run_id,
        feature_set_version="1.0.0",
        algorithm_version="1.0.0",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        status="SUCCESS",
        total_entities_processed=10,
        total_records_generated=10,
        canonical_result_hash="mock_feature_run_hash",
    )
    session.add(run_record)
    session.commit()
    return run_record
