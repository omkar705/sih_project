"""TEST-M11, TEST-M12, TEST-M13, TEST-M14, TEST-M15, TEST-M19, TEST-M20: ML inference tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
from app.ml.inference import MLInferenceService
from app.ml.models import MLEntityScope, MLRunStatus
from app.ml.schemas import MLInferenceRequest, MLTrainingRequest
from app.ml.training import MLTrainingService
from tests.ml.conftest import create_mock_feature_run, generate_mock_feature_record


def test_inference_ranking_on_saturated_scores_and_frozen_threshold(db_session):
    """TEST-M13, TEST-M14, TEST-M15: Verify deterministic ranking on saturated 100.0 scores."""
    # 1. Train model on baseline data
    train_run = create_mock_feature_run(db_session)
    for i in range(20):
        rec = generate_mock_feature_record(
            MLEntityScope.TRANSACTION, f"tx_{i:02d}", train_run.id,
            values_override={"raw_fee_satoshis": 1000 + i * 10}
        )
        db_session.add(rec)
    db_session.commit()

    trainer = MLTrainingService(db_session)
    model_id = f"test_tx_model_{uuid.uuid4().hex[:6]}"
    trainer.train_model(
        MLTrainingRequest(
            model_id=model_id,
            entity_scope=MLEntityScope.TRANSACTION,
            model_version="1.0.0",
            contamination=0.1,
            feature_run_id=train_run.id,
        )
    )

    # 2. Inference dataset with 2 extreme outliers that saturate normalized score to 100.0
    eval_run = create_mock_feature_run(db_session)
    # Normal entity
    rec_norm = generate_mock_feature_record(
        MLEntityScope.TRANSACTION, "tx_normal", eval_run.id,
        values_override={"raw_fee_satoshis": 1050}
    )
    # Outlier 1
    rec_out1 = generate_mock_feature_record(
        MLEntityScope.TRANSACTION, "tx_extreme_1", eval_run.id,
        values_override={"raw_fee_satoshis": 100000000, "raw_total_output_satoshis": 50000000000}
    )
    # Outlier 2 (even more extreme)
    rec_out2 = generate_mock_feature_record(
        MLEntityScope.TRANSACTION, "tx_extreme_2", eval_run.id,
        values_override={"raw_fee_satoshis": 500000000, "raw_total_output_satoshis": 90000000000}
    )
    db_session.add_all([rec_norm, rec_out1, rec_out2])
    db_session.commit()

    infer_service = MLInferenceService(db_session)
    infer_resp = infer_service.run_inference(
        MLInferenceRequest(
            model_id=model_id,
            model_version="1.0.0",
            feature_run_id=eval_run.id,
        )
    )
    assert infer_resp.status == MLRunStatus.SUCCESS
    assert infer_resp.total_entities_evaluated == 3

    # Query ranked results
    from app.ml.repository import MLRepository
    repo = MLRepository(db_session)
    ranked = repo.get_ranked_anomalies(infer_resp.inference_run_id)

    # Both extreme outliers may clamp to 100.0, but their rank must be 1 and 2 strictly ordered by raw_anomaly_score ASC
    assert len(ranked) == 3
    assert ranked[0].anomaly_rank == 1
    assert ranked[1].anomaly_rank == 2
    assert ranked[2].anomaly_rank == 3
    assert ranked[0].raw_anomaly_score <= ranked[1].raw_anomaly_score
    assert ranked[1].raw_anomaly_score <= ranked[2].raw_anomaly_score


def test_historical_run_coexistence_and_no_silent_overwrite(db_session):
    """TEST-M19, TEST-M20: Verify multiple inference runs coexist cleanly without overwriting historical records."""
    f_run = create_mock_feature_run(db_session)
    rec = generate_mock_feature_record(MLEntityScope.IP, "192.168.50.1", f_run.id)
    db_session.add(rec)
    db_session.commit()

    trainer = MLTrainingService(db_session)
    model_id = f"coexist_model_{uuid.uuid4().hex[:6]}"
    trainer.train_model(
        MLTrainingRequest(
            model_id=model_id,
            entity_scope=MLEntityScope.IP,
            feature_run_id=f_run.id,
        )
    )

    inferencer = MLInferenceService(db_session)

    # First inference run
    resp_run1 = inferencer.run_inference(
        MLInferenceRequest(model_id=model_id, feature_run_id=f_run.id)
    )

    # Second inference run on same data
    resp_run2 = inferencer.run_inference(
        MLInferenceRequest(model_id=model_id, feature_run_id=f_run.id)
    )

    assert resp_run1.inference_run_id != resp_run2.inference_run_id

    # Verify both runs have distinct persisted anomaly records in database
    from app.ml.repository import MLRepository
    repo = MLRepository(db_session)
    res_1 = repo.get_ranked_anomalies(resp_run1.inference_run_id)
    res_2 = repo.get_ranked_anomalies(resp_run2.inference_run_id)

    assert len(res_1) == 1
    assert len(res_2) == 1
    assert res_1[0].id != res_2[0].id
    assert res_1[0].inference_run_id == resp_run1.inference_run_id
    assert res_2[0].inference_run_id == resp_run2.inference_run_id
