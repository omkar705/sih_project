"""Canonical serialization and deterministic SHA-256 hashing for Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Canonical Result Hash: The result hash strictly represents the ANALYTICAL RESULT,
   not the execution run.
2. Sensitivity:
   - Changing parameters alters the result hash.
   - Changing feature set version or algorithm version alters the result hash.
   - Changing underlying evidence, graph snapshot, or temporal findings alters the result hash.
3. Volatile Metadata Exclusion:
   - run_id, started_at, completed_at, duration_ms, status, error_message,
     and created_at are STRICTLY EXCLUDED.
4. Floating-Point Rounding:
   - All float values are rounded to exactly 6 decimal places before serialization
     to guarantee platform-independent determinism.
"""

import hashlib
import json
from typing import Any

from app.feature.models import BehavioralFeatureRecord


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


def serialize_record_canonical(record: BehavioralFeatureRecord) -> dict[str, Any]:
    """Serialize a single behavioral feature record into canonical dictionary for hashing.

    All evidence lists, participant lists, and parameters are deterministically sorted.
    All float values are rounded to 6 decimal places.
    Volatile metadata is strictly excluded.
    """
    clean_values = {
        k: canonicalize_value(v) for k, v in sorted(record.feature_values.items())
    }

    return {
        "entity_type": str(record.entity_type).strip(),
        "entity_id": str(record.entity_id).strip(),
        "feature_set_version": str(record.feature_set_version).strip(),
        "activity_count": int(record.activity_count),
        "total_satoshis": int(record.total_satoshis) if record.total_satoshis is not None else None,
        "graph_degree": int(record.graph_degree),
        "temporal_burst_count": int(record.temporal_burst_count),
        "motif_count": int(record.motif_count),
        "correlation_count": int(record.correlation_count),
        "feature_values": clean_values,
        "supporting_transaction_ids": sorted(
            set(str(tx).lower().strip() for tx in record.supporting_transaction_ids if tx)
        ),
        "supporting_network_observation_ids": sorted(
            set(str(fp).strip() for fp in record.supporting_network_observation_ids if fp)
        ),
        "supporting_unified_observation_ids": sorted(
            set(str(uid).strip() for uid in record.supporting_unified_observation_ids if uid)
        ),
        "supporting_address_ids": sorted(
            set(str(a).strip() for a in record.supporting_address_ids if a)
        ),
        "supporting_correlation_ids": sorted(
            set(str(c).strip() for c in record.supporting_correlation_ids if c)
        ),
        "supporting_temporal_finding_ids": sorted(
            set(str(t).strip() for t in record.supporting_temporal_finding_ids if t)
        ),
        "supporting_provenance_ids": sorted(
            set(int(p) for p in record.supporting_provenance_ids if p is not None)
        ),
        "deterministic_feature_key": str(record.deterministic_feature_key).strip(),
    }


def compute_deterministic_feature_key(
    entity_type: str,
    entity_id: str,
    feature_set_version: str,
    feature_values: dict[str, Any],
    supporting_transaction_ids: list[str],
    supporting_network_observation_ids: list[str],
    supporting_unified_observation_ids: list[str],
    supporting_address_ids: list[str],
    supporting_correlation_ids: list[str],
    supporting_temporal_finding_ids: list[str],
    supporting_provenance_ids: list[int],
) -> str:
    """Compute deterministic SHA-256 key for a single entity's feature record."""
    canonical_entity_doc = {
        "entity_type": str(entity_type).strip(),
        "entity_id": str(entity_id).strip(),
        "feature_set_version": str(feature_set_version).strip(),
        "feature_values": {
            k: canonicalize_value(v) for k, v in sorted(feature_values.items())
        },
        "supporting_transaction_ids": sorted(
            set(str(tx).lower().strip() for tx in supporting_transaction_ids if tx)
        ),
        "supporting_network_observation_ids": sorted(
            set(str(fp).strip() for fp in supporting_network_observation_ids if fp)
        ),
        "supporting_unified_observation_ids": sorted(
            set(str(uid).strip() for uid in supporting_unified_observation_ids if uid)
        ),
        "supporting_address_ids": sorted(
            set(str(a).strip() for a in supporting_address_ids if a)
        ),
        "supporting_correlation_ids": sorted(
            set(str(c).strip() for c in supporting_correlation_ids if c)
        ),
        "supporting_temporal_finding_ids": sorted(
            set(str(t).strip() for t in supporting_temporal_finding_ids if t)
        ),
        "supporting_provenance_ids": sorted(
            set(int(p) for p in supporting_provenance_ids if p is not None)
        ),
    }

    raw_json = canonical_json_dump(canonical_entity_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()


def compute_canonical_feature_result_hash(
    feature_set_version: str,
    algorithm_version: str,
    parameters: dict[str, Any],
    input_scope: dict[str, Any],
    records: list[BehavioralFeatureRecord],
) -> str:
    """Compute deterministic canonical feature result hash using SHA-256.

    Canonical document structure:
    - feature_set_version
    - algorithm_version
    - parameters (compact sorted JSON)
    - input_scope (compact sorted JSON)
    - records: sorted strictly by (entity_type, entity_id)
    """
    clean_params = {k: canonicalize_value(v) for k, v in sorted(parameters.items())}
    clean_scope = {k: canonicalize_value(v) for k, v in sorted(input_scope.items())}

    # Sort records strictly by (entity_type, entity_id)
    sorted_records = sorted(
        records, key=lambda r: (str(r.entity_type).strip(), str(r.entity_id).strip())
    )
    serialized_records = [serialize_record_canonical(r) for r in sorted_records]

    canonical_doc = {
        "feature_set_version": str(feature_set_version).strip(),
        "algorithm_version": str(algorithm_version).strip(),
        "parameters": clean_params,
        "input_scope": clean_scope,
        "records": serialized_records,
    }

    raw_json = canonical_json_dump(canonical_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
