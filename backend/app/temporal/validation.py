"""13-point temporal integrity validation engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. No Orphan Findings: Every persisted finding must trace to authoritative
   persisted evidence and valid provenance records.
2. Path-Specific Provenance: Direct TX -> TX prov, Network -> Net prov,
   Unified -> Uni prov, Cross-layer -> Correlation prov.
3. MULTI_ENTITY Scope Integrity: entity_type='MULTI_ENTITY' <-> entity_id='MULTI_ENTITY',
   with sorted participating_entity_ids list in parameters.
4. Non-Accusatory Language: Zero criminal labels or legal conclusions.
5. Deterministic Key Integrity: Finding key must perfectly match canonical SHA-256 calculation.
"""

from typing import Any
import re

from app.temporal.models import (
    EvidenceClass,
    MULTI_ENTITY_SCOPE_TOKEN,
    TemporalFinding,
    TemporalFindingType,
)
from app.temporal.resolver import compute_deterministic_finding_key

PROHIBITED_TERMS = {
    "criminal", "crime", "guilty", "fraud", "stolen", "launderer",
    "money laundering", "illicit", "illegal", "suspect", "thief", "wallet owner"
}


class TemporalValidationError(Exception):
    """Raised when a temporal finding fails forensic validation."""
    pass


def validate_temporal_finding(
    finding: TemporalFinding,
    analysis_version: str,
) -> None:
    """Execute 13-point validation on a temporal finding before database persistence."""

    # 1. Window bounds valid
    if finding.window_start > finding.window_end:
        raise TemporalValidationError(
            f"Invalid window bounds: window_start ({finding.window_start}) > window_end ({finding.window_end})"
        )

    # 2. Elapsed seconds valid
    if finding.elapsed_seconds < 0.0:
        raise TemporalValidationError(f"Invalid elapsed_seconds: {finding.elapsed_seconds} < 0.0")

    # 3. Event count valid
    if finding.event_count < 1:
        raise TemporalValidationError(f"Invalid event_count: {finding.event_count} < 1")

    # 4. Exact integer Satoshis (BIGINT / Python int)
    if finding.value_satoshis is not None:
        if not isinstance(finding.value_satoshis, int):
            raise TemporalValidationError(
                f"value_satoshis must be an exact integer, got {type(finding.value_satoshis)}"
            )
        if finding.value_satoshis < 0:
            raise TemporalValidationError(f"value_satoshis cannot be negative: {finding.value_satoshis}")

    # 5. Evidence class is strictly OBSERVED or DERIVED
    if finding.evidence_class not in (EvidenceClass.OBSERVED, EvidenceClass.DERIVED):
        raise TemporalValidationError(f"Invalid evidence_class: {finding.evidence_class}")

    # 6. MULTI_ENTITY scope rule
    if finding.entity_type == MULTI_ENTITY_SCOPE_TOKEN:
        if finding.entity_id != MULTI_ENTITY_SCOPE_TOKEN:
            raise TemporalValidationError(
                f"MULTI_ENTITY finding must use entity_id='{MULTI_ENTITY_SCOPE_TOKEN}', got '{finding.entity_id}'"
            )
        participants = finding.parameters.get("participating_entity_ids")
        if not participants or not isinstance(participants, list) or len(participants) < 2:
            raise TemporalValidationError(
                "MULTI_ENTITY finding requires participating_entity_ids list with >= 2 entities in parameters"
            )
        if participants != sorted(participants):
            raise TemporalValidationError("participating_entity_ids in parameters must be sorted")
    else:
        if finding.entity_id == MULTI_ENTITY_SCOPE_TOKEN:
            raise TemporalValidationError(
                f"Single entity type {finding.entity_type} cannot use entity_id '{MULTI_ENTITY_SCOPE_TOKEN}'"
            )

    # 7. Disallowed motif rejection
    motif_type = finding.parameters.get("motif_type")
    if motif_type in ("RAPID_RELAY_TO_SPEND", "TRANSACTION_SPEND_CHAIN"):
        raise TemporalValidationError(
            f"Unsupported motif '{motif_type}' rejected: Phase 3 schema does not support unpersisted spend chains"
        )

    # 8. Zero orphan findings (must have supporting evidence IDs)
    has_supporting_evidence = bool(
        finding.supporting_transaction_ids
        or finding.supporting_network_observation_ids
        or finding.supporting_unified_observation_ids
        or finding.supporting_correlation_ids
    )
    if not has_supporting_evidence:
        raise TemporalValidationError(f"Orphan finding detected: finding {finding.id} has zero supporting evidence IDs")

    # 9. Path-specific provenance verification
    # Direct transaction findings
    if finding.finding_type in (TemporalFindingType.TRANSACTION_VELOCITY_SPIKE, TemporalFindingType.VALUE_VELOCITY_FLOW):
        if not finding.supporting_provenance_ids:
            raise TemporalValidationError(f"Direct transaction finding {finding.id} missing supporting provenance")
    # Network observation findings
    elif finding.finding_type == TemporalFindingType.ACTIVITY_BURST and finding.entity_type == "IP":
        if not finding.supporting_provenance_ids:
            raise TemporalValidationError(f"Network activity burst {finding.id} missing supporting provenance")
    # Cross-layer findings
    elif finding.finding_type in (TemporalFindingType.TEMPORAL_CO_OCCURRENCE, TemporalFindingType.TEMPORAL_MOTIF):
        if not finding.supporting_provenance_ids:
            raise TemporalValidationError(f"Cross-layer finding {finding.id} missing supporting provenance")

    # 10. Zero-duration velocity invariant
    if finding.elapsed_seconds == 0.0:
        if finding.finding_type in (TemporalFindingType.TRANSACTION_VELOCITY_SPIKE, TemporalFindingType.VALUE_VELOCITY_FLOW):
            if not finding.parameters.get("is_instantaneous"):
                raise TemporalValidationError("Zero-duration finding must have parameters['is_instantaneous'] = True")
            if "rate_events_per_sec" in finding.parameters and finding.parameters["rate_events_per_sec"] is not None:
                raise TemporalValidationError("Zero-duration velocity rate must be None")
            if "satoshis_per_sec" in finding.parameters and finding.parameters["satoshis_per_sec"] is not None:
                raise TemporalValidationError("Zero-duration satoshis_per_sec rate must be None")

    # 11. Non-accusatory explanation check
    expl_lower = finding.explanation.lower()
    for term in PROHIBITED_TERMS:
        if re.search(r"\b" + re.escape(term) + r"\b", expl_lower):
            raise TemporalValidationError(f"Prohibited accusatory term '{term}' in finding explanation")

    # 12. Mandatory disclaimer present for co-occurrence and coordination
    if finding.finding_type in (TemporalFindingType.TEMPORAL_CO_OCCURRENCE, TemporalFindingType.COORDINATED_ACTIVITY_CANDIDATE):
        if "does not imply" not in expl_lower and "not imply" not in expl_lower:
            raise TemporalValidationError(
                f"Mandatory non-attribution disclaimer missing from explanation: {finding.explanation}"
            )

    # 13. Finding key strictly matches canonical SHA-256 calculation
    expected_key = compute_deterministic_finding_key(
        analysis_version=analysis_version,
        finding_type=str(finding.finding_type.value if hasattr(finding.finding_type, "value") else finding.finding_type),
        entity_type=finding.entity_type,
        entity_id=finding.entity_id,
        window_start=finding.window_start,
        window_end=finding.window_end,
        event_count=finding.event_count,
        elapsed_seconds=finding.elapsed_seconds,
        value_satoshis=finding.value_satoshis,
        supporting_transaction_ids=finding.supporting_transaction_ids,
        supporting_network_observation_ids=finding.supporting_network_observation_ids,
        supporting_unified_observation_ids=finding.supporting_unified_observation_ids,
        supporting_correlation_ids=finding.supporting_correlation_ids,
        parameters=finding.parameters,
    )
    if finding.deterministic_finding_key != expected_key:
        raise TemporalValidationError(
            f"Deterministic finding key mismatch. Expected {expected_key}, got {finding.deterministic_finding_key}"
        )


def validate_temporal_findings_batch(
    findings: list[TemporalFinding],
    analysis_version: str,
) -> None:
    """Validate a complete batch of temporal findings."""
    for finding in findings:
        validate_temporal_finding(finding, analysis_version)
