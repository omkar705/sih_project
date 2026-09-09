"""Post-hoc heuristic explainability in raw empirical units for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Analytical Heuristic Labeling:
   - Method is explicitly labeled 'POST_HOC_MARGINAL_DEVIATION_HEURISTIC'.
   - It is an analytical approximation, NOT an exact tree decomposition, Shapley value,
     or causal attribution.
2. Raw Empirical Units Invariant:
   - All investigator-facing explanation values (feature_value, baseline_median, baseline_iqr,
     deviation_metric) MUST be exposed in original empirical units (Satoshis, seconds, counts, ratios).
   - Transformed, scaled, or log-space values are never presented as raw measurements.
3. Dimensionally Consistent Combination:
   - Robust z-scores and marginal decision impacts are each normalized into dimensionless
     [0, 1] proportions summing to 1 across features before linear combination.
"""

from typing import Any
import numpy as np

from app.feature.definitions import FeatureRegistry
from app.feature.models import FeatureEntityType
from app.ml.models import AttributionMethod, FeatureAttribution, MLEntityScope, MLExplanation
from app.ml.preprocessor import MLPreprocessor


class MLExplanationService:
    """Generates deterministic post-hoc heuristic feature attributions in original empirical units."""

    @classmethod
    def explain_entity(
        cls,
        iso_forest: Any,
        preprocessor: MLPreprocessor,
        entity_id: str,
        entity_scope: MLEntityScope,
        raw_feature_dict: dict[str, Any],
        feature_baseline_stats: dict[str, dict[str, float]],
        raw_score: float,
        normalized_score: float,
        anomaly_rank: int,
        alpha: float = 0.5,
        epsilon: float = 1e-6,
        top_k: int = 3,
    ) -> MLExplanation:
        """Compute post-hoc heuristic feature influence and synthesize narrative explanation.

        Args:
            iso_forest: Fitted IsolationForest instance.
            preprocessor: Fitted MLPreprocessor instance.
            entity_id: Target entity identifier.
            entity_scope: IP, TRANSACTION, or ADDRESS.
            raw_feature_dict: Original empirical Phase 7 feature values.
            feature_baseline_stats: Baseline medians and IQRs in original empirical units.
            raw_score: Entity's raw Isolation Forest decision score.
            normalized_score: Entity's normalized [0.0 - 100.0] score.
            anomaly_rank: Entity's deterministic ordinal rank.
            alpha: Weight balancing z-score vs marginal score impact (default 0.5).
            epsilon: Numerical stability constant.
            top_k: Number of top contributing features to return (default 3).

        Returns:
            MLExplanation domain object.
        """
        feature_names = preprocessor.feature_names
        d = len(feature_names)

        # 1. Reconstruct raw 1xD array for this entity
        x_raw = np.zeros((1, d), dtype=np.float64)
        for j, fname in enumerate(feature_names):
            val = raw_feature_dict.get(fname)
            try:
                x_raw[0, j] = float(val) if val is not None else np.nan
            except (ValueError, TypeError):
                x_raw[0, j] = np.nan

        # 2. Compute Robust Z-Scores in raw empirical space: z_j = |x_j - m_j| / max(IQR_j, eps)
        z_scores = np.zeros(d, dtype=np.float64)
        for j, fname in enumerate(feature_names):
            stats = feature_baseline_stats.get(fname, {"median": 0.0, "iqr": 0.0})
            m_j = stats.get("median", 0.0)
            iqr_j = stats.get("iqr", 0.0)
            val = x_raw[0, j]
            if not np.isnan(val):
                z_scores[j] = abs(val - m_j) / max(iqr_j, epsilon)
            else:
                z_scores[j] = 0.0

        # Normalized z-score fraction summing to 1
        z_sum = np.sum(z_scores) + epsilon
        z_tilde = z_scores / z_sum

        # 3. Compute Marginal Model Decision Score Impact: Delta_s_j = max(0, s(x) - s(x_{\j=m_j}))
        # In Isolation Forest: lower score = more anomalous.
        # Replacing feature j with median brings observation toward normal, increasing decision score.
        # Shift = s(x_{\j = m_j}) - s(x).
        delta_s = np.zeros(d, dtype=np.float64)
        x_prep = preprocessor.transform(x_raw)

        for j, fname in enumerate(feature_names):
            x_perturbed_raw = np.copy(x_raw)
            stats = feature_baseline_stats.get(fname, {"median": 0.0, "iqr": 0.0})
            x_perturbed_raw[0, j] = stats.get("median", 0.0)

            x_perturbed_prep = preprocessor.transform(x_perturbed_raw)
            s_perturbed = float(iso_forest.decision_function(x_perturbed_prep)[0])

            # Positive impact means replacing with baseline median normalized the entity
            shift = s_perturbed - raw_score
            delta_s[j] = max(0.0, shift)

        # Normalized marginal impact fraction summing to 1
        delta_sum = np.sum(delta_s) + epsilon
        delta_tilde = delta_s / delta_sum

        # 4. Combined Analytical Post-Hoc Heuristic Influence: C_j = alpha * z_tilde + (1 - alpha) * delta_tilde
        c_scores = alpha * z_tilde + (1.0 - alpha) * delta_tilde

        # 5. Extract top-K features
        sorted_indices = np.argsort(-c_scores)[:top_k]
        top_attributions: list[dict[str, Any]] = []

        f_scope = FeatureEntityType(entity_scope.value)

        for idx in sorted_indices:
            fname = feature_names[idx]
            stats = feature_baseline_stats.get(fname, {"median": 0.0, "iqr": 0.0})
            med = stats.get("median", 0.0)
            iqr = stats.get("iqr", 0.0)
            raw_val = raw_feature_dict.get(fname)

            # Metadata from closed registry
            try:
                fdef = FeatureRegistry.get_definition(f_scope, fname)
                units = fdef.units
                description = fdef.description
            except Exception:
                units = "metric"
                description = fname

            top_attributions.append(
                {
                    "feature_name": fname,
                    "feature_value": raw_val,
                    "baseline_median": round(med, 6),
                    "baseline_iqr": round(iqr, 6),
                    "deviation_metric": round(float(z_scores[idx]), 6),
                    "heuristic_influence_score": round(float(c_scores[idx]), 6),
                    "units": units,
                    "description": description,
                }
            )

        # 6. Synthesize narrative explanation text
        narrative_parts = []
        for rank_i, attr in enumerate(top_attributions, 1):
            narrative_parts.append(
                f"({rank_i}) {attr['feature_name']} is {attr['feature_value']} {attr['units']} "
                f"(baseline median: {attr['baseline_median']}, IQR: {attr['baseline_iqr']})"
            )
        drivers_summary = "; ".join(narrative_parts)

        explanation_text = (
            f"{entity_scope.value} entity '{entity_id}' is flagged as behaviorally anomalous "
            f"(Normalized Score: {normalized_score:.2f}, Rank: {anomaly_rank}). "
            f"Primary heuristic drivers: {drivers_summary}."
        )

        import uuid
        return MLExplanation(
            id=uuid.uuid4(),
            anomaly_result_id=uuid.uuid4(),  # Linked during persistence
            entity_type=entity_scope.value,
            entity_id=entity_id,
            attribution_method=AttributionMethod.POST_HOC_MARGINAL_DEVIATION_HEURISTIC.value,
            top_contributing_features=top_attributions,
            explanation_text=explanation_text,
        )
