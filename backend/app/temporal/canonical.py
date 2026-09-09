"""Canonical serialization and deterministic SHA-256 result hashing for Phase 6.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Canonical Result Hash: The result hash strictly represents the ANALYTICAL RESULT,
   not the execution run.
2. Sensitivity:
   - Changing parameters (e.g. W=30s -> 60s) alters the result hash.
   - Changing algorithm version alters the result hash.
   - Changing underlying evidence alters the result hash.
3. Volatile Metadata Exclusion:
   - analysis_run_id, started_at, completed_at, duration_ms, status, error_message,
     and created_at are STRICTLY EXCLUDED.
"""

import hashlib
import json
from typing import Any

from app.temporal.models import TemporalFinding
from app.temporal.resolver import format_canonical_utc


def canonical_json_dump(obj: Any) -> str:
    """Serialize object to compact canonical JSON string with sorted keys."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def serialize_finding_canonical(finding: TemporalFinding) -> dict[str, Any]:
    """Serialize a single temporal finding into canonical dictionary for hashing.

    All evidence lists, participant lists, and parameters are deterministically sorted.
    All timestamps use canonical UTC format.
    Volatile metadata is excluded.
    """
    # Canonicalize parameters (sorting participant lists if present)
    clean_params = dict(finding.parameters)
    if "participating_entity_ids" in clean_params:
        clean_params["participating_entity_ids"] = sorted(
            str(p).strip() for p in clean_params["participating_entity_ids"]
        )

    return {
        "finding_type": str(finding.finding_type.value if hasattr(finding.finding_type, "value") else finding.finding_type),
        "entity_type": str(finding.entity_type).strip(),
        "entity_id": str(finding.entity_id).strip(),
        "window_start": format_canonical_utc(finding.window_start),
        "window_end": format_canonical_utc(finding.window_end),
        "event_count": int(finding.event_count),
        "elapsed_seconds": round(float(finding.elapsed_seconds), 6),
        "value_satoshis": int(finding.value_satoshis) if finding.value_satoshis is not None else None,
        "supporting_transaction_ids": sorted(set(str(tx).lower().strip() for tx in finding.supporting_transaction_ids if tx)),
        "supporting_network_observation_ids": sorted(set(str(fp).strip() for fp in finding.supporting_network_observation_ids if fp)),
        "supporting_unified_observation_ids": sorted(set(str(uid).strip() for uid in finding.supporting_unified_observation_ids if uid)),
        "supporting_correlation_ids": sorted(set(str(c).strip() for c in finding.supporting_correlation_ids if c)),
        "supporting_provenance_ids": sorted(set(str(p).strip() for p in finding.supporting_provenance_ids if p)),
        "evidence_class": str(finding.evidence_class.value if hasattr(finding.evidence_class, "value") else finding.evidence_class),
        "explanation": str(finding.explanation).strip(),
        "parameters": clean_params,
        "deterministic_finding_key": str(finding.deterministic_finding_key).strip(),
    }


def compute_canonical_temporal_result_hash(
    algorithm_version: str,
    analysis_parameters: dict[str, Any],
    input_scope: dict[str, Any],
    findings: list[TemporalFinding],
) -> str:
    """Compute deterministic canonical temporal result hash using SHA-256 with standard cryptographic collision resistance.

    Canonical document structure:
    - algorithm_version
    - analysis_parameters (compact sorted JSON)
    - input_scope (compact sorted JSON)
    - findings: sorted strictly by deterministic_finding_key
    """
    # 1. Canonicalize parameters
    clean_params = dict(analysis_parameters)

    # 2. Canonicalize input scope
    clean_scope = dict(input_scope)

    # 3. Sort findings strictly by deterministic_finding_key
    sorted_findings = sorted(findings, key=lambda f: f.deterministic_finding_key)
    serialized_findings = [serialize_finding_canonical(f) for f in sorted_findings]

    canonical_doc = {
        "algorithm_version": algorithm_version.strip(),
        "analysis_parameters": clean_params,
        "input_scope": clean_scope,
        "findings": serialized_findings,
    }

    raw_json = canonical_json_dump(canonical_doc)
    return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
