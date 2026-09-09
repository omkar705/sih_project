"""TEST-M18: Provenance traceability tests for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
from app.ml.inference import MLInferenceService
from app.ml.models import MLEntityScope
from app.ml.repository import MLRepository
from app.ml.schemas import MLInferenceRequest, MLTrainingRequest
from app.ml.training import MLTrainingService
from tests.ml.conftest import create_mock_feature_run, generate_mock_feature_record


def test_anomaly_result_provenance_traceability(db_session):
    """TEST-M18: Verify anomaly results preserve supporting_provenance_ids back to Phase 3–6 evidence."""
    f_run = create_mock_feature_run(db_session)

    # Entity with specific provenance IDs
    rec = generate_mock_feature_record(
        MLEntityScope.IP, "192.168.1.100", f_run.id, provenance_ids=[42, 43, 44]
    )
    db_session.add(rec)
    db_session.commit()

    trainer = MLTrainingService(db_session)
    model_id = f"prov_ip_model_{uuid.uuid4().hex[:6]}"
    trainer.train_model(
        MLTrainingRequest(
            model_id=model_id,
            entity_scope=MLEntityScope.IP,
            feature_run_id=f_run.id,
        )
    )

    inferencer = MLInferenceService(db_session)
    resp = inferencer.run_inference(
        MLInferenceRequest(
            model_id=model_id,
            feature_run_id=f_run.id,
        )
    )

    repo = MLRepository(db_session)
    results = repo.get_ranked_anomalies(resp.inference_run_id)

    assert len(results) == 1
    assert results[0].supporting_provenance_ids == [42, 43, 44]
    assert results[0].feature_record_id == rec.id
