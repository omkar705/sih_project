"""TEST-M06, TEST-M12: Deterministic canonical serialization and result hashing tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
from app.ml.canonical import (
    canonical_json_dump,
    canonicalize_value,
    compute_canonical_inference_result_hash,
    compute_deterministic_ml_result_key,
    compute_model_config_hash,
)
from app.ml.models import MLAnomalyResult


def test_float_canonicalization_6_decimal_places():
    """Verify that floating-point numbers round strictly to 6 decimal places."""
    assert canonicalize_value(1.12345678) == 1.123457
    assert canonicalize_value(0.1000001) == 0.1
    assert canonicalize_value(100.0) == 100.0
    assert canonicalize_value(123) == 123


def test_deterministic_ml_result_key_sensitivity():
    """Verify that changing any feature value or score changes the result key."""
    key1 = compute_deterministic_ml_result_key(
        entity_type="ADDRESS",
        entity_id="addr1",
        feature_record_id=str(uuid.uuid4()),
        feature_set_version="1.0.0",
        model_id="model1",
        model_version="1.0.0",
        raw_anomaly_score=-0.25,
        normalized_anomaly_score=85.0,
        is_anomaly=True,
        threshold_used=-0.15,
        supporting_provenance_ids=[101, 102],
    )
    key2 = compute_deterministic_ml_result_key(
        entity_type="ADDRESS",
        entity_id="addr1",
        feature_record_id=str(uuid.uuid4()),
        feature_set_version="1.0.0",
        model_id="model1",
        model_version="1.0.0",
        raw_anomaly_score=-0.250001,  # Slight change
        normalized_anomaly_score=85.0,
        is_anomaly=True,
        threshold_used=-0.15,
        supporting_provenance_ids=[101, 102],
    )
    assert key1 != key2


def test_compute_canonical_inference_result_hash_deterministic():
    """Verify inference result hash determinism across execution order."""
    run_id = uuid.uuid4()
    f_run_id = uuid.uuid4()
    res1 = MLAnomalyResult(
        id=uuid.uuid4(),
        inference_run_id=run_id,
        feature_record_id=uuid.uuid4(),
        entity_type="ADDRESS",
        entity_id="addr_b",
        raw_anomaly_score=-0.1,
        normalized_anomaly_score=60.0,
        anomaly_rank=2,
        is_anomaly=False,
        threshold_used=-0.15,
        model_version="1.0.0",
        feature_set_version="1.0.0",
        supporting_provenance_ids=[101],
        deterministic_result_key="key_b",
    )
    res2 = MLAnomalyResult(
        id=uuid.uuid4(),
        inference_run_id=run_id,
        feature_record_id=uuid.uuid4(),
        entity_type="ADDRESS",
        entity_id="addr_a",
        raw_anomaly_score=-0.3,
        normalized_anomaly_score=90.0,
        anomaly_rank=1,
        is_anomaly=True,
        threshold_used=-0.15,
        model_version="1.0.0",
        feature_set_version="1.0.0",
        supporting_provenance_ids=[102],
        deterministic_result_key="key_a",
    )

    # Hash should be invariant to input list order since it sorts by (entity_type, entity_id)
    hash_order_1 = compute_canonical_inference_result_hash(
        model_id="test_model",
        model_version="1.0.0",
        feature_run_id=str(f_run_id),
        parameters={"threshold": -0.15},
        results=[res1, res2],
    )
    hash_order_2 = compute_canonical_inference_result_hash(
        model_id="test_model",
        model_version="1.0.0",
        feature_run_id=str(f_run_id),
        parameters={"threshold": -0.15},
        results=[res2, res1],
    )
    assert hash_order_1 == hash_order_2
