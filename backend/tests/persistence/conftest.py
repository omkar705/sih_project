"""Fixtures for Phase 3 PostgreSQL persistence test suite.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from app.db.session import get_engine
from app.db.repositories.persistence_service import EvidencePersistenceService


@pytest.fixture(scope="session")
def engine():
    """Session-scoped SQLAlchemy engine."""
    eng = get_engine()
    yield eng


@pytest.fixture(scope="function")
def db_session(engine):
    """Function-scoped SQLAlchemy database session."""
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session: Session = session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def clean_db(db_session: Session):
    """Truncate all 12 persistence tables cleanly before test execution."""
    tables = [
        "evidence_conflicts",
        "quarantined_records",
        "unified_observations",
        "address_transactions",
        "blockchain_addresses",
        "network_observations",
        "transaction_outputs",
        "transaction_inputs",
        "blockchain_transactions",
        "record_provenance",
        "ingestion_runs",
        "evidence_files",
    ]
    with db_session.begin():
        for t in tables:
            # Check if table exists before truncating
            check_stmt = text(
                "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'public' AND table_name = :t);"
            )
            exists = db_session.execute(check_stmt, {"t": t}).scalar()
            if exists:
                db_session.execute(text(f"TRUNCATE TABLE {t} CASCADE;"))
    yield


@pytest.fixture
def persistence_service():
    """Return an EvidencePersistenceService instance."""
    return EvidencePersistenceService()
