"""TEST-M03, TEST-M04: Deterministic preprocessing and imputation tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import numpy as np
from app.ml.preprocessor import MLPreprocessor


def test_missing_value_median_imputation():
    """TEST-M03: Verify that NaNs are imputed with training medians."""
    fnames = ["feat_a", "feat_b"]
    # Training data: col 0 has med 20.0, col 1 has med 5.0
    X_train = np.array([
        [10.0, 5.0],
        [20.0, 5.0],
        [30.0, np.nan],
    ])
    prep = MLPreprocessor(fnames)
    X_prep = prep.fit_transform(X_train)

    assert prep.imputation_medians["feat_a"] == 20.0
    assert prep.imputation_medians["feat_b"] == 5.0
    assert not np.any(np.isnan(X_prep))

    # Evaluation transform: single row with NaNs receives frozen medians
    X_eval = np.array([[np.nan, np.nan]])
    X_eval_prep = prep.transform(X_eval)
    assert not np.any(np.isnan(X_eval_prep))


def test_constant_feature_handling():
    """TEST-M04: Verify zero-variance features are recorded and handled stably."""
    fnames = ["const_feat", "active_feat"]
    X = np.array([
        [0.0, 1.0],
        [0.0, 2.0],
        [0.0, 3.0],
    ])
    prep = MLPreprocessor(fnames)
    X_prep = prep.fit_transform(X)

    assert "const_feat" in prep.zero_variance_features
    assert not np.any(np.isnan(X_prep))
