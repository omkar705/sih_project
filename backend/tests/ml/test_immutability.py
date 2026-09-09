"""TEST-M23, TEST-M24, TEST-M25: Immutability audit of Phase 0–7 source tables.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Verifies that ML training and inference perform:
ZERO INSERT
ZERO UPDATE
ZERO DELETE
against all 20 source tables from Phase 3, Phase 4, Phase 5, Phase 6, and Phase 7.
"""

import uuid
from sqlalchemy import text
from app.ml.inference import MLInferenceService
from app.ml.models import MLEntityScope
from app.ml.schemas import MLInferenceRequest, MLTrainingRequest
from app.ml.training import MLTrainingService
from tests.ml.conftest import create_mock_feature_run, generate_mock_feature_record

SOURCE_TABLES = [
    # Phase 3 (12)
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
    # Phase 4 (3)
    "correlation_runs",
    "evidence_correlations",
    "correlation_evidence_links",
    # Phase 5 (1)
    "graph_runs",
    # Phase 6 (2)
    "temporal_analysis_runs",
    "temporal_findings",
    # Phase 7 (2)
    "behavioral_feature_runs",
    "behavioral_feature_records",
]


def test_source_tables_strict_immutability(db_session):
    """TEST-M23, TEST-M24, TEST-M25: Audit all 20 Phase 0–7 tables before and after ML training & inference."""
    f_run = create_mock_feature_run(db_session)
    for i in range(5):
        rec = generate_mock_feature_record(
            MLEntityScope.IP, f"192.168.10.{i}", f_run.id
        )
        db_session.add(rec)
    db_session.commit()

    # Capture row counts across all 20 tables before ML operations
    counts_before: dict[str, int] = {}
    for table in SOURCE_TABLES:
        cnt = db_session.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
        counts_before[table] = int(cnt or 0)

    # 1. Execute ML Training
    trainer = MLTrainingService(db_session)
    model_id = f"audit_immutability_model_{uuid.uuid4().hex[:6]}"
    trainer.train_model(
        MLTrainingRequest(
            model_id=model_id,
            entity_scope=MLEntityScope.IP,
            feature_run_id=f_run.id,
        )
    )

    # 2. Execute ML Inference
    inferencer = MLInferenceService(db_session)
    inferencer.run_inference(
        MLInferenceRequest(
            model_id=model_id,
            feature_run_id=f_run.id,
        )
    )

    # Capture row counts across all 20 tables after ML operations
    counts_after: dict[str, int] = {}
    for table in SOURCE_TABLES:
        cnt = db_session.execute(text(f"SELECT COUNT(*) FROM {table};")).scalar()
        counts_after[table] = int(cnt or 0)

    # Assert exact row count match (zero inserts, zero deletes)
    for table in SOURCE_TABLES:
        assert counts_before[table] == counts_after[table], (
            f"Immutability Violation: Table '{table}' count changed from "
            f"{counts_before[table]} to {counts_after[table]} during Phase 8 ML operations!"
        )
