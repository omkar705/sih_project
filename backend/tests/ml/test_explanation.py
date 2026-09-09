"""TEST-M16, TEST-M17: Post-hoc heuristic explainability and raw empirical units tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import numpy as np
from sklearn.ensemble import IsolationForest

from app.ml.explanation import MLExplanationService
from app.ml.models import AttributionMethod, MLEntityScope
from app.ml.preprocessor import MLPreprocessor


def test_post_hoc_heuristic_attribution_math_and_raw_units():
    """TEST-M16, TEST-M17: Verify attribution calculation, heuristic labeling, and raw unit preservation."""
    fnames = [
        "raw_total_output_satoshis",
        "raw_fee_satoshis",
        "raw_input_count",
    ]

    # Preprocessor and IsolationForest
    prep = MLPreprocessor(fnames)
    X_baseline = np.array([
        [1000000.0, 1000.0, 2.0],
        [1500000.0, 1200.0, 2.0],
        [1200000.0, 1100.0, 2.0],
        [1100000.0, 1050.0, 2.0],
    ])
    X_prep = prep.fit_transform(X_baseline)
    iso = IsolationForest(n_estimators=10, random_state=42)
    iso.fit(X_prep)

    # Anomaly entity with extreme satoshis and fee
    raw_dict = {
        "raw_total_output_satoshis": 5000000000,  # 50 BTC
        "raw_fee_satoshis": 10000000,            # 0.1 BTC
        "raw_input_count": 2,
    }
    stats = {
        "raw_total_output_satoshis": {"median": 1150000.0, "iqr": 350000.0},
        "raw_fee_satoshis": {"median": 1075.0, "iqr": 125.0},
        "raw_input_count": {"median": 2.0, "iqr": 0.0},
    }

    exp = MLExplanationService.explain_entity(
        iso_forest=iso,
        preprocessor=prep,
        entity_id="test_tx_anom",
        entity_scope=MLEntityScope.TRANSACTION,
        raw_feature_dict=raw_dict,
        feature_baseline_stats=stats,
        raw_score=-0.35,
        normalized_score=95.0,
        anomaly_rank=1,
    )

    # 1. Verify heuristic label
    assert exp.attribution_method == AttributionMethod.POST_HOC_MARGINAL_DEVIATION_HEURISTIC.value

    # 2. Verify top contributing features are in raw empirical units
    assert len(exp.top_contributing_features) > 0
    top_f = exp.top_contributing_features[0]

    # Raw value must NOT be log1p or scaled; must match the original raw integer/float
    assert top_f["feature_value"] in [5000000000, 10000000, 2]
    assert top_f["baseline_median"] in [1150000.0, 1075.0, 2.0]
    assert "satoshis" in top_f["units"].lower() or "count" in top_f["units"].lower()

    # 3. Verify narrative text synthesis
    assert "flagged as behaviorally anomalous" in exp.explanation_text
    assert "test_tx_anom" in exp.explanation_text
