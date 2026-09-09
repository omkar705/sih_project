"""Test fixtures and mock factories for Phase 9 Investigative Intelligence Layer test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

import pytest
from sqlalchemy.orm import Session, sessionmaker

from app.db.models.blockchain import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
)
from app.db.models.evidence import RecordProvenanceModel
from app.db.models.feature import (
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
)
from app.db.models.intelligence import (
    InvestigativeExplanationModel,
    InvestigativePriorityModel,
    InvestigativePriorityRunModel,
    InvestigativeSignalModel,
)
from app.db.models.ml import (
    MLAnomalyResultModel,
    MLExplanationModel,
    MLInferenceRunModel,
    MLModel,
)
from app.db.models.network import NetworkObservationModel
from app.db.models.temporal import (
    TemporalAnalysisRunModel,
    TemporalFindingModel,
)
from app.db.session import get_engine
from app.intelligence.models import (
    AtomicSignal,
    EvidenceClass,
    FusedEntityIntelligence,
    IndependenceAuditResult,
    PriorityBand,
    PriorityConfiguration,
    PriorityEvaluation,
    SignalSource,
)


@pytest.fixture(scope="session")
def db_session_factory():
    """Create a database session factory bound to the test engine."""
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


def create_mock_atomic_signal(
    entity_type: str = "IP",
    entity_id: str = "192.168.1.100",
    source_subsystem: SignalSource = SignalSource.ML,
    signal_type: str = "ML_ANOMALY_OUTLIER",
    raw_value: float = 85.0,
    raw_unit: str = "anomaly_score_pct",
    normalized_intensity: float = 0.85,
    evidence_class: EvidenceClass = EvidenceClass.INFERRED,
    provenance_ids: Optional[List[int]] = None,
) -> AtomicSignal:
    """Helper to create an AtomicSignal dataclass instance."""
    return AtomicSignal(
        entity_type=entity_type,
        entity_id=entity_id,
        source_subsystem=source_subsystem,
        signal_type=signal_type,
        raw_value=raw_value,
        raw_unit=raw_unit,
        normalized_intensity=normalized_intensity,
        normalization_method="MOCK_NORMALIZATION",
        evidence_class=evidence_class,
        analytical_description=f"Mock analytical signal for {entity_id}",
        supporting_evidence_table="mock_table",
        supporting_evidence_id=str(uuid.uuid4()),
        supporting_provenance_ids=provenance_ids if provenance_ids is not None else [1, 2],
    )
