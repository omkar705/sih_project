from datetime import datetime, timezone
import pytest
from unittest.mock import MagicMock
import uuid

from app.evaluation.schemas import SeedStabilityReport
from app.evaluation.stability import ModelStabilityEvaluator
from app.ml.models import MLEntityScope
from app.ml.schemas import MLAnomalyResultResponse, MLInferenceResponse, MLTrainingResponse, MLRunStatus


def test_stability_statistical_metrics():
    """Verify Spearman, Kendall, and Jaccard statistics without DB calls."""
    evaluator = ModelStabilityEvaluator(session=MagicMock())

    # Test identical ranking gives correlation 1.0
    x = [10.0, 20.0, 30.0, 40.0]
    y = [10.0, 20.0, 30.0, 40.0]
    assert pytest.approx(evaluator._calculate_spearman(x, y), abs=1e-3) == 1.0
    assert pytest.approx(evaluator._calculate_kendall(x, y), abs=1e-3) == 1.0

    # Test reverse ranking gives correlation -1.0
    y_rev = [40.0, 30.0, 20.0, 10.0]
    assert pytest.approx(evaluator._calculate_spearman(x, y_rev), abs=1e-3) == -1.0
    assert pytest.approx(evaluator._calculate_kendall(x, y_rev), abs=1e-3) == -1.0

    # Test Jaccard
    assert evaluator._jaccard(["a", "b"], ["a", "b"]) == 1.0
    assert evaluator._jaccard(["a", "b"], ["c", "d"]) == 0.0
    assert evaluator._jaccard(["a", "b"], ["b", "c"]) == pytest.approx(1 / 3)


def test_evaluate_stability_with_mock_ml_service():
    """Test full evaluate_stability workflow with controlled seed outputs."""
    session = MagicMock()
    evaluator = ModelStabilityEvaluator(session=session)

    # Mock MLService
    mock_ml = MagicMock()
    evaluator.ml_service = mock_ml

    def mock_train(req):
        return MLTrainingResponse(
            model_id=req.model_id,
            model_version="1.0.0",
            entity_scope=req.entity_scope.value,
            training_run_id=uuid.uuid4(),
            status=MLRunStatus.SUCCESS,
            total_entities_trained=5,
            raw_threshold=-0.1,
            normalized_threshold=60.0,
            artifact_hash="dummy_hash",
        )

    def mock_inference(req):
        return MLInferenceResponse(
            inference_run_id=uuid.uuid4(),
            model_id=req.model_id,
            model_version=req.model_version,
            feature_run_id=req.feature_run_id,
            status=MLRunStatus.SUCCESS,
            total_entities_evaluated=5,
            total_anomalies_flagged=2,
            applied_raw_threshold=-0.1,
            applied_normalized_threshold=60.0,
            canonical_result_hash="dummy_inf_hash",
        )

    # Seed-dependent anomalies
    def mock_get_ranked(run_id, limit=1000):
        now = datetime.now(timezone.utc)
        return [
            MLAnomalyResultResponse(
                id=uuid.uuid4(),
                inference_run_id=run_id,
                feature_record_id=uuid.uuid4(),
                entity_type="TRANSACTION",
                entity_id="tx_1",
                raw_anomaly_score=-0.25,
                normalized_anomaly_score=90.0,
                anomaly_rank=1,
                is_anomaly=True,
                threshold_used=60.0,
                model_version="1.0.0",
                feature_set_version="1.0.0",
                supporting_provenance_ids=[],
                deterministic_result_key="key1",
                created_at=now,
            ),
            MLAnomalyResultResponse(
                id=uuid.uuid4(),
                inference_run_id=run_id,
                feature_record_id=uuid.uuid4(),
                entity_type="TRANSACTION",
                entity_id="tx_2",
                raw_anomaly_score=-0.20,
                normalized_anomaly_score=80.0,
                anomaly_rank=2,
                is_anomaly=True,
                threshold_used=60.0,
                model_version="1.0.0",
                feature_set_version="1.0.0",
                supporting_provenance_ids=[],
                deterministic_result_key="key2",
                created_at=now,
            ),
            MLAnomalyResultResponse(
                id=uuid.uuid4(),
                inference_run_id=run_id,
                feature_record_id=uuid.uuid4(),
                entity_type="TRANSACTION",
                entity_id="tx_3",
                raw_anomaly_score=0.05,
                normalized_anomaly_score=50.0,
                anomaly_rank=3,
                is_anomaly=False,
                threshold_used=60.0,
                model_version="1.0.0",
                feature_set_version="1.0.0",
                supporting_provenance_ids=[],
                deterministic_result_key="key3",
                created_at=now,
            ),
            MLAnomalyResultResponse(
                id=uuid.uuid4(),
                inference_run_id=run_id,
                feature_record_id=uuid.uuid4(),
                entity_type="TRANSACTION",
                entity_id="tx_4",
                raw_anomaly_score=0.10,
                normalized_anomaly_score=40.0,
                anomaly_rank=4,
                is_anomaly=False,
                threshold_used=60.0,
                model_version="1.0.0",
                feature_set_version="1.0.0",
                supporting_provenance_ids=[],
                deterministic_result_key="key4",
                created_at=now,
            ),
            MLAnomalyResultResponse(
                id=uuid.uuid4(),
                inference_run_id=run_id,
                feature_record_id=uuid.uuid4(),
                entity_type="TRANSACTION",
                entity_id="tx_5",
                raw_anomaly_score=0.20,
                normalized_anomaly_score=30.0,
                anomaly_rank=5,
                is_anomaly=False,
                threshold_used=60.0,
                model_version="1.0.0",
                feature_set_version="1.0.0",
                supporting_provenance_ids=[],
                deterministic_result_key="key5",
                created_at=now,
            ),
        ]

    mock_ml.train_model.side_effect = mock_train
    mock_ml.run_inference.side_effect = mock_inference
    mock_ml.get_ranked_anomalies.side_effect = mock_get_ranked

    report = evaluator.evaluate_stability(
        feature_run_id=uuid.uuid4(),
        seeds=[42, 101, 2024],
        entity_scope=MLEntityScope.TRANSACTION,
    )

    assert isinstance(report, SeedStabilityReport)
    assert report.tested_seeds == [42, 101, 2024]
    # Identical rankings across seeds means spearman rho = 1.0
    assert report.spearman_rho_mean == pytest.approx(1.0)
    assert report.kendall_tau_mean == pytest.approx(1.0)
    assert report.top_k_jaccard_similarity[5] == pytest.approx(1.0)
