"""Deterministic serialization and hashing utilities for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import date, datetime
from enum import Enum
import hashlib
import json
from typing import Any, Dict, List, Sequence
import uuid


def canonical_json(obj: Any) -> str:
    """Serialize an object to a deterministic canonical JSON string.

    Rules:
    - Object keys sorted lexicographically
    - Compact separators (no whitespace: ',', ':')
    - Floats rounded to 6 decimal places to prevent platform float representation drift
    - Enums converted to their string value
    - UUIDs converted to string
    - Datetimes converted to ISO-8601 UTC string
    - UTF-8 encoding without ASCII escaping
    """

    def _default_encoder(o: Any) -> Any:
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        if isinstance(o, uuid.UUID):
            return str(o)
        if isinstance(o, Enum):
            return o.value
        if hasattr(o, "to_dict") and callable(o.to_dict):
            return o.to_dict()
        if isinstance(o, float):
            return round(o, 6)
        raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")

    def _normalize(data: Any) -> Any:
        if isinstance(data, dict):
            return {k: _normalize(v) for k, v in sorted(data.items())}
        if isinstance(data, (list, tuple, set)):
            return [_normalize(item) for item in data]
        if isinstance(data, float):
            return round(data, 6)
        if isinstance(data, Enum):
            return data.value
        if isinstance(data, uuid.UUID):
            return str(data)
        if isinstance(data, (datetime, date)):
            return data.isoformat()
        if hasattr(data, "to_dict") and callable(data.to_dict):
            return _normalize(data.to_dict())
        return data

    normalized = _normalize(obj)
    return json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=_default_encoder,
    )


def compute_sha256(content: str) -> str:
    """Compute cryptographic SHA-256 hexadecimal digest."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def compute_deterministic_priority_key(
    entity_type: str,
    entity_id: str,
    priority_score: float,
    subsystem_scores: Dict[str, float],
    methodology_version: str,
    provenance_ids: Sequence[int],
) -> str:
    """Compute deterministic SHA-256 key for a specific entity priority evaluation.

    Encapsulates:
    - Entity identity
    - Priority score (2 decimal places)
    - Subsystem scores (canonical sorted order)
    - Version of scoring methodology
    - Supporting Phase 3 provenance IDs (sorted, deduplicated)
    """
    sorted_prov = sorted(list(set(provenance_ids)))
    sorted_subsystems = {k: round(v, 4) for k, v in sorted(subsystem_scores.items())}

    canonical_payload = {
        "entity_type": str(entity_type).strip().upper(),
        "entity_id": str(entity_id).strip(),
        "priority_score": round(priority_score, 2),
        "subsystem_scores": sorted_subsystems,
        "methodology_version": str(methodology_version).strip(),
        "provenance_ids": sorted_prov,
    }

    serialized = canonical_json(canonical_payload)
    return compute_sha256(serialized)


def compute_canonical_run_hash(
    run_parameters: Dict[str, Any],
    entity_priority_keys: Sequence[str],
) -> str:
    """Compute canonical result hash across an entire investigative priority run.

    Encapsulates:
    - Run parameters and configuration
    - Lexicographically sorted list of all entity deterministic priority keys
    """
    canonical_payload = {
        "parameters": run_parameters,
        "entity_keys": sorted(list(entity_priority_keys)),
    }
    serialized = canonical_json(canonical_payload)
    return compute_sha256(serialized)
