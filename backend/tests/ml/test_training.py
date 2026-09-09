"""TEST-M05, TEST-M07, TEST-M10, TEST-M14, TEST-M27, TEST-M29, TEST-M30: Model training tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
import pytest
from app.ml.models import MLEntityScope, MLRunStatus
from app.ml.schemas import MLTrainingRequest
from app.ml.training import MLTrainingService
from tests.ml.conftest import create_mock_feature_run, generate_mock_feature_record


def test_random_seed_reproducibility_and_threshold_freezing(db_session):
    """TEST-M07, TEST-M14: Verify identical random seeds produce identical thresholds and models."""
    f_run = create_mock_feature_run(db_session)

    # Insert 10 mock address feature records
    for i in range(10):
        rec = generate_mock_feature_record(
            MLEntityScope.ADDRESS, f"addr_{i}", f_run.id, values_override={"raw_temporal_burst_count": i}
        )
        db_session.add(rec)
    db_session.commit()

    service = MLTrainingService(db_session)
    uid_suffix = uuid.uuid4().hex[:6]
    req1 = MLTrainingRequest(
        model_id=f"test_isoforest_{uid_suffix}_a",
        entity_scope=MLEntityScope.ADDRESS,
        model_version="1.0.0",
        random_state=42,
        contamination=0.1,
        feature_run_id=f_run.id,
    )
    resp1 = service.train_model(req1)
    assert resp1.status == MLRunStatus.SUCCESS
    assert resp1.total_entities_trained == 10
    assert isinstance(resp1.raw_threshold, float)

    # Train second model with same seed and data
    req2 = MLTrainingRequest(
        model_id=f"test_isoforest_{uid_suffix}_b",
        entity_scope=MLEntityScope.ADDRESS,
        model_version="1.0.0",
        random_state=42,
        contamination=0.1,
        feature_run_id=f_run.id,
    )
    resp2 = service.train_model(req2)
    assert resp2.raw_threshold == resp1.raw_threshold
    assert resp2.normalized_threshold == resp1.normalized_threshold


def test_empty_dataset_handling(db_session):
    """TEST-M29: Verify empty feature record set raises graceful error."""
    service = MLTrainingService(db_session)
    req = MLTrainingRequest(
        model_id="empty_model",
        entity_scope=MLEntityScope.IP,
        feature_run_id=uuid.uuid4(),  # Non-existent run
    )
    with pytest.raises(ValueError, match="No feature records found"):
        service.train_model(req)


def test_single_entity_training(db_session):
    """TEST-M30: Verify single entity training executes stably without crashing."""
    f_run = create_mock_feature_run(db_session)
    rec = generate_mock_feature_record(MLEntityScope.IP, "10.0.0.1", f_run.id)
    db_session.add(rec)
    db_session.commit()

    service = MLTrainingService(db_session)
    req = MLTrainingRequest(
        model_id=f"single_ip_{uuid.uuid4().hex[:6]}",
        entity_scope=MLEntityScope.IP,
        feature_run_id=f_run.id,
    )
    resp = service.train_model(req)
    assert resp.status == MLRunStatus.SUCCESS
    assert resp.total_entities_trained == 1


def test_model_version_sensitivity(db_session):
    """TEST-M10: Verify distinct versions of the same model_id can be trained and saved."""
    f_run = create_mock_feature_run(db_session)
    for i in range(5):
        rec = generate_mock_feature_record(MLEntityScope.IP, f"10.0.0.{i}", f_run.id)
        db_session.add(rec)
    db_session.commit()

    service = MLTrainingService(db_session)
    model_name = f"versioned_model_{uuid.uuid4().hex[:6]}"

    resp_v1 = service.train_model(
        MLTrainingRequest(
            model_id=model_name,
            entity_scope=MLEntityScope.IP,
            model_version="1.0.0",
            contamination=0.05,
            feature_run_id=f_run.id,
        )
    )
    resp_v2 = service.train_model(
        MLTrainingRequest(
            model_id=model_name,
            entity_scope=MLEntityScope.IP,
            model_version="1.1.0",
            contamination=0.10,
            feature_run_id=f_run.id,
        )
    )
    assert resp_v1.model_version == "1.0.0"
    assert resp_v2.model_version == "1.1.0"


def test_model_dependency_pinned_verification():
    """TEST-M27: Verify that scikit-learn version is strictly pinned to 1.6.1."""
    import sklearn
    import numpy
    import joblib

    assert sklearn.__version__ == "1.6.1"
    assert numpy.__version__.startswith("2.")
    assert joblib.__version__.startswith("1.")
