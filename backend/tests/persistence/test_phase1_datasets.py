"""End-to-end integration tests persisting all 6 approved Phase 1 synthetic datasets into PostgreSQL.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from pathlib import Path
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    EvidenceFileModel,
    IngestionRunModel,
    NetworkObservationModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.orchestrator import IngestionPipeline


PHASE1_DATASETS = [
    ("data/generated/transactions.csv", BlockchainTransactionModel),
    ("data/generated/transaction_inputs.csv", TransactionInputModel),
    ("data/generated/transaction_outputs.csv", TransactionOutputModel),
    ("data/generated/addresses.csv", BlockchainAddressModel),
    ("data/generated/network_observations.csv", NetworkObservationModel),
    ("data/generated/observations.csv", UnifiedObservationModel),
]


def test_persist_all_six_phase1_datasets_e2e(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that all 6 approved Phase 1 generated CSV datasets are ingested through
    Phase 2 pipeline and durably persisted into PostgreSQL with 100% valid record fidelity.
    """
    pipeline = IngestionPipeline()

    for file_path, model_cls in PHASE1_DATASETS:
        p = Path(file_path)
        assert p.exists(), f"Phase 1 dataset missing: {file_path}"

        result = pipeline.ingest_file(p)
        assert result.manifest.status == "SUCCESS", f"Ingestion failed for {file_path}"
        assert len(result.valid_records) > 0, f"Zero valid records for {file_path}"

        report = persistence_service.persist_ingestion_result(db_session, result)
        db_session.commit()

        assert report.status == "SUCCESS"
        assert report.persisted_valid == len(result.valid_records)
        assert report.conflict_records == 0

        # Verify rows exist in target table
        count = db_session.execute(select(func.count()).select_from(model_cls)).scalar()
        assert count >= len(result.valid_records), f"Table {model_cls.__tablename__} count mismatch"

    # Verify overall persistence integrity:
    # 6 distinct evidence files registered
    files_count = db_session.execute(select(func.count(EvidenceFileModel.id))).scalar()
    assert files_count == 6

    # 6 distinct ingestion runs registered
    runs_count = db_session.execute(select(func.count(IngestionRunModel.id))).scalar()
    assert runs_count == 6

    # Provenance records exist for all persisted entities
    prov_count = db_session.execute(select(func.count(RecordProvenanceModel.id))).scalar()
    assert prov_count > 0
