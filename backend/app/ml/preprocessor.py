"""Deterministic preprocessing, median imputation, and power-law scaling for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Leakage-Free Preprocessing:
   - Median values, IQR scalers, and imputation thresholds are fitted EXCLUSIVELY on training data.
   - Inference applies frozen preprocessor parameters via transform() only.
2. Deterministic Imputation:
   - Nullable interval features are imputed using frozen training medians (or 0.0 if all null).
3. Zero-Variance Tracking:
   - Constant features in the training batch are flagged and recorded in preprocessing_config.
"""

from typing import Any
import numpy as np
from sklearn.preprocessing import RobustScaler


# Features that naturally exhibit extreme power-law distributions (> 10^6 dynamic range)
POWER_LAW_FEATURE_PATTERNS = [
    "raw_total_output_satoshis",
    "raw_total_received_satoshis",
    "raw_total_spent_satoshis",
    "raw_net_value_satoshis",
    "raw_fee_satoshis",
    "raw_active_duration_seconds",
]


class MLPreprocessor:
    """Fitted deterministic preprocessor managing imputation, log1p transform, and RobustScaler."""

    def __init__(self, feature_names: list[str]):
        self.feature_names = list(feature_names)
        self.imputation_medians: dict[str, float] = {}
        self.zero_variance_features: list[str] = []
        self.power_law_features: list[str] = [
            f for f in feature_names if f in POWER_LAW_FEATURE_PATTERNS
        ]
        self.scaler = RobustScaler()
        self.is_fitted = False

    def fit(self, X: np.ndarray) -> "MLPreprocessor":
        """Fit imputation medians, identify constant features, and fit RobustScaler on training matrix."""
        if X.ndim != 2 or X.shape[1] != len(self.feature_names):
            raise ValueError(
                f"Matrix shape {X.shape} incompatible with feature names count {len(self.feature_names)}"
            )

        n_samples, n_features = X.shape
        X_imputed = np.copy(X)

        # 1. Compute frozen medians and impute NaNs
        self.imputation_medians.clear()
        self.zero_variance_features.clear()

        for j, fname in enumerate(self.feature_names):
            col = X[:, j]
            valid_mask = ~np.isnan(col)
            if np.any(valid_mask):
                med = float(np.median(col[valid_mask]))
                # Check for zero variance
                if np.all(col[valid_mask] == col[valid_mask][0]):
                    self.zero_variance_features.append(fname)
            else:
                med = 0.0
                self.zero_variance_features.append(fname)

            self.imputation_medians[fname] = med
            X_imputed[~valid_mask, j] = med

        # 2. Apply log1p to extreme power-law features
        X_transformed = np.copy(X_imputed)
        for j, fname in enumerate(self.feature_names):
            if fname in self.power_law_features:
                col = X_transformed[:, j]
                X_transformed[:, j] = np.sign(col) * np.log1p(np.abs(col))

        # 3. Fit RobustScaler
        if n_samples > 0:
            self.scaler.fit(X_transformed)

        self.is_fitted = True
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        """Apply frozen median imputation, log1p transform, and RobustScaler transform."""
        if not self.is_fitted:
            raise RuntimeError("MLPreprocessor must be fitted before transform can be called.")

        if X.ndim != 2 or X.shape[1] != len(self.feature_names):
            raise ValueError(
                f"Matrix shape {X.shape} incompatible with feature names count {len(self.feature_names)}"
            )

        X_imputed = np.copy(X)

        # 1. Impute using frozen medians
        for j, fname in enumerate(self.feature_names):
            med = self.imputation_medians.get(fname, 0.0)
            nan_mask = np.isnan(X_imputed[:, j])
            X_imputed[nan_mask, j] = med

        # 2. Apply log1p transform to power-law features
        X_transformed = np.copy(X_imputed)
        for j, fname in enumerate(self.feature_names):
            if fname in self.power_law_features:
                col = X_transformed[:, j]
                X_transformed[:, j] = np.sign(col) * np.log1p(np.abs(col))

        # 3. Apply RobustScaler
        if len(X_transformed) > 0:
            return self.scaler.transform(X_transformed)
        return X_transformed

    def fit_transform(self, X: np.ndarray) -> np.ndarray:
        """Fit on X and return transformed matrix."""
        return self.fit(X).transform(X)

    def get_config(self) -> dict[str, Any]:
        """Return JSON-serializable preprocessing configuration."""
        center_list = (
            self.scaler.center_.tolist()
            if hasattr(self.scaler, "center_") and self.scaler.center_ is not None
            else []
        )
        scale_list = (
            self.scaler.scale_.tolist()
            if hasattr(self.scaler, "scale_") and self.scaler.scale_ is not None
            else []
        )

        return {
            "scaler_type": "RobustScaler",
            "imputation_medians": self.imputation_medians,
            "zero_variance_features": self.zero_variance_features,
            "power_law_features": self.power_law_features,
            "scaler_center": center_list,
            "scaler_scale": scale_list,
        }

    @classmethod
    def from_config(
        cls, config: dict[str, Any], feature_names: list[str]
    ) -> "MLPreprocessor":
        """Reconstruct a fitted MLPreprocessor from stored configuration."""
        instance = cls(feature_names)
        instance.imputation_medians = {
            k: float(v) for k, v in config.get("imputation_medians", {}).items()
        }
        instance.zero_variance_features = list(config.get("zero_variance_features", []))
        instance.power_law_features = list(config.get("power_law_features", []))

        center = config.get("scaler_center", [])
        scale = config.get("scaler_scale", [])
        if center and scale:
            instance.scaler.center_ = np.array(center, dtype=np.float64)
            instance.scaler.scale_ = np.array(scale, dtype=np.float64)

        instance.is_fitted = True
        return instance
