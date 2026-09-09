"""Canonical serialization and deterministic SHA-256 hashing for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Canonical Result Hash: Strictly represents the analytical inference result, not the execution run.
2. Volatile Metadata Exclusion: run_id, started_at, completed_at, duration_ms, status,
   error_message, and created_at are strictly excluded from analytical result hashes.
3. Floating-Point Rounding: All float values are rounded to exactly 6 decimal places
   before serialization to guarantee platform-independent determinism.
"""

import hashlib
import json
from typing import Any

from app.ml.models import MLAnomalyResult


def canonical_json_dump(obj: Any) -> str:
    """Serialize object to compact canonical JSON string with sorted keys."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def canonicalize_value(val: Any) -> Any:
    """Canonicalize a single value, rounding floats to 6 decimal places."""
    if isinstance(val, float):
        return round(val, 6)
    if isinstance(val, dict):
        return {k: canonicalize_value(v) for k, v in sorted(val.items())}
    if isinstance(val, (list, tuple, set)):
        return [canonicalize_value(v) for v in val]
    return val


def compute_deterministic_ml_result_key(
    entity_type: str,
    entity_id: str,
    feature_record_id: str,
    feature_set_version: str,
    model_id: str,
    model_version: str,
    raw_anomaly_score: float,
    normalized_anomaly_score: float,
    is_anomaly: bool,
    threshold_used: float,
    supporting_provenance_ids: list[int],
) -> str:
    """Compute deterministic SHA-256 key for a single entity's ML anomaly result."""
    canonical_entity_doc = {
        "entity_id": str(entity_id).strip(),
        "entity_type": str(entity_type).strip(),
        "feature_record_id": str(feature_record_id).strip(),
        "feature_set_version": str(feature_set_version).strip(),
        "is_anomaly": bool(is_anomaly),
        "model_id": str(model_id).strip(),
        "model_version": str(model_version).strip(),
        "normalized_anomaly_score": canonicalize_value(normalized_anomaly_score),
        "raw_anomaly_score": canonicalize_value(raw_anomaly_score),
        "supporting_provenance_ids": sorted(
            set(int(p) for p in supporting_provenance_ids if p is not None)
        ),
        "threshold_used": canonicalize_value(threshold_used),
    }
    raw_json = canonical_json_dump(canonical_entity_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()


def compute_canonical_inference_result_hash(
    model_id: str,
    model_version: str,
    feature_run_id: str,
    parameters: dict[str, Any],
    results: list[MLAnomalyResult],
) -> str:
    """Compute deterministic canonical inference result hash using SHA-256.

    Canonical document structure:
    - model_id
    - model_version
    - feature_run_id
    - parameters (compact sorted JSON)
    - results: sorted strictly by (entity_type, entity_id)
    """
    clean_params = {k: canonicalize_value(v) for k, v in sorted(parameters.items())}

    # Sort results strictly by (entity_type, entity_id)
    sorted_results = sorted(
        results, key=lambda r: (str(r.entity_type).strip(), str(r.entity_id).strip())
    )

    serialized_results = [
        {
            "entity_type": str(r.entity_type).strip(),
            "entity_id": str(r.entity_id).strip(),
            "raw_anomaly_score": canonicalize_value(r.raw_anomaly_score),
            "normalized_anomaly_score": canonicalize_value(r.normalized_anomaly_score),
            "anomaly_rank": int(r.anomaly_rank),
            "is_anomaly": bool(r.is_anomaly),
            "threshold_used": canonicalize_value(r.threshold_used),
            "deterministic_result_key": str(r.deterministic_result_key).strip(),
            "supporting_provenance_ids": sorted(
                set(int(p) for p in r.supporting_provenance_ids if p is not None)
            ),
        }
        for r in sorted_results
    ]

    canonical_doc = {
        "feature_run_id": str(feature_run_id).strip(),
        "model_id": str(model_id).strip(),
        "model_version": str(model_version).strip(),
        "parameters": clean_params,
        "results": serialized_results,
    }

    raw_json = canonical_json_dump(canonical_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()


def compute_model_config_hash(
    model_id: str,
    model_version: str,
    entity_scope: str,
    feature_set_version: str,
    feature_names: list[str],
    hyperparameters: dict[str, Any],
    preprocessing_config: dict[str, Any],
) -> str:
    """Compute deterministic SHA-256 hash for model configuration."""
    canonical_config_doc = {
        "entity_scope": str(entity_scope).strip(),
        "feature_names": sorted(str(f).strip() for f in feature_names),
        "feature_set_version": str(feature_set_version).strip(),
        "hyperparameters": {
            k: canonicalize_value(v) for k, v in sorted(hyperparameters.items())
        },
        "model_id": str(model_id).strip(),
        "model_version": str(model_version).strip(),
        "preprocessing_config": {
            k: canonicalize_value(v) for k, v in sorted(preprocessing_config.items())
        },
    }
    raw_json = canonical_json_dump(canonical_config_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
