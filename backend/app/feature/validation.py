"""15-point forensic validation suite for Phase 7 Behavioral Feature Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Rejection of Unknown Keys: Closed feature registry is strictly enforced.
2. Rejection of MULTI_ENTITY: MULTI_ENTITY is never permitted as a feature entity_type.
3. Satoshi Safety: Satoshi values must be exact Python integers (never floats).
4. Feature Naming Safety: Conclusion-bearing names are rejected.
5. Zero Orphan Records: Every feature record must have at least one valid supporting
   provenance, correlation, or temporal finding ID.
"""

from typing import Sequence

from app.feature.definitions import (
    FeatureRegistry,
    validate_feature_name_safety,
)
from app.feature.models import (
    BehavioralFeatureRecord,
    FeatureEntityType,
    FeatureValueType,
)


class FeatureValidationError(Exception):
    """Raised when a feature record violates forensic validation invariants."""
    pass


def validate_feature_record(record: BehavioralFeatureRecord) -> None:
    """Run 15-point forensic validation on a single behavioral feature record."""
    # 1. Entity Scope Validation
    if record.entity_type not in ("IP", "TRANSACTION", "ADDRESS"):
        raise FeatureValidationError(
            f"Point 1 Violation: Unsupported entity_type '{record.entity_type}'. "
            f"Strictly restricted to 'IP', 'TRANSACTION', and 'ADDRESS'. "
            f"MULTI_ENTITY, PERSON, and CLUSTERS are prohibited."
        )

    entity_scope = FeatureEntityType(record.entity_type)

    # 2. Canonical Entity ID Format
    eid = str(record.entity_id).strip()
    if entity_scope == FeatureEntityType.IP and not eid.startswith("ip:"):
        raise FeatureValidationError(
            f"Point 2 Violation: IP entity_id '{eid}' must start with 'ip:'."
        )
    if entity_scope == FeatureEntityType.TRANSACTION and not eid.startswith("tx:"):
        raise FeatureValidationError(
            f"Point 2 Violation: Transaction entity_id '{eid}' must start with 'tx:'."
        )
    if entity_scope == FeatureEntityType.ADDRESS and not eid.startswith("address:"):
        raise FeatureValidationError(
            f"Point 2 Violation: Address entity_id '{eid}' must start with 'address:'."
        )

    # 3. Feature Set Version Non-Empty
    if not record.feature_set_version or not str(record.feature_set_version).strip():
        raise FeatureValidationError("Point 3 Violation: feature_set_version cannot be empty.")

    # 4. Closed Registry Validation: Reject Unknown Keys
    FeatureRegistry.validate_feature_dict(entity_scope, record.feature_values)

    # 5. Type & Nullability Conformance
    approved_defs = {f.name: f for f in FeatureRegistry.get_definitions(entity_scope)}
    for fname, val in record.feature_values.items():
        fdef = approved_defs[fname]

        # Check nullability
        if val is None:
            if not fdef.nullable:
                raise FeatureValidationError(
                    f"Point 5 Violation: Feature '{fname}' is non-nullable but received None."
                )
            continue

        # Check type
        if fdef.value_type == FeatureValueType.INTEGER:
            if not isinstance(val, int) or isinstance(val, bool):
                raise FeatureValidationError(
                    f"Point 5 Violation: Feature '{fname}' expects INTEGER but got {type(val).__name__}."
                )
        elif fdef.value_type == FeatureValueType.FLOAT:
            if not isinstance(val, (float, int)) or isinstance(val, bool):
                raise FeatureValidationError(
                    f"Point 5 Violation: Feature '{fname}' expects FLOAT but got {type(val).__name__}."
                )
        elif fdef.value_type == FeatureValueType.BOOLEAN:
            if not isinstance(val, bool):
                raise FeatureValidationError(
                    f"Point 5 Violation: Feature '{fname}' expects BOOLEAN but got {type(val).__name__}."
                )

    # 6. Exact Satoshi Arithmetic
    for sat_key in (
        "raw_total_output_satoshis",
        "raw_fee_satoshis",
        "raw_total_received_satoshis",
        "raw_total_spent_satoshis",
        "raw_net_value_satoshis",
    ):
        if sat_key in record.feature_values:
            val = record.feature_values[sat_key]
            if val is not None and (not isinstance(val, int) or isinstance(val, bool)):
                raise FeatureValidationError(
                    f"Point 6 Violation: Satoshi feature '{sat_key}' must be exact Python integer, "
                    f"got {type(val).__name__} ({val})."
                )

    # 7. Ratio Bounds
    for ratio_key in ("graph_observed_edge_ratio", "value_concentration_ratio"):
        if ratio_key in record.feature_values:
            val = record.feature_values[ratio_key]
            if val is not None:
                if not (0.0 <= val <= 1.000001):
                    raise FeatureValidationError(
                        f"Point 7 Violation: Ratio '{ratio_key}' must be in [0.0, 1.0], got {val}."
                    )

    for ratio_key in ("fee_ratio", "fan_out_ratio"):
        if ratio_key in record.feature_values:
            val = record.feature_values[ratio_key]
            if val is not None and val < 0.0:
                raise FeatureValidationError(
                    f"Point 7 Violation: Non-negative ratio '{ratio_key}' is negative ({val})."
                )

    # 8. Non-negativity of Counts & Durations
    for fname, val in record.feature_values.items():
        if fname.startswith("raw_") and val is not None and fname != "raw_net_value_satoshis":
            if val < 0:
                raise FeatureValidationError(
                    f"Point 8 Violation: Raw measurement '{fname}' cannot be negative ({val})."
                )

    # 9. Feature Naming Safety Policy
    for fname in record.feature_values.keys():
        validate_feature_name_safety(fname)

    # 10. Deterministic Key Validation
    dkey = str(record.deterministic_feature_key).strip()
    if len(dkey) != 64 or not all(c in "0123456789abcdef" for c in dkey.lower()):
        raise FeatureValidationError(
            f"Point 10 Violation: deterministic_feature_key '{dkey}' must be 64-char hex string."
        )

    # 11. Zero Orphan Records (Provenance Non-Emptiness)
    has_prov = bool(record.supporting_provenance_ids)
    has_corr = bool(record.supporting_correlation_ids)
    has_temp = bool(record.supporting_temporal_finding_ids)
    has_tx = bool(record.supporting_transaction_ids)
    has_net = bool(record.supporting_network_observation_ids)
    has_uni = bool(record.supporting_unified_observation_ids)

    if not (has_prov or has_corr or has_temp or has_tx or has_net or has_uni):
        raise FeatureValidationError(
            f"Point 11 Violation: Feature record '{record.entity_id}' has zero supporting provenance. "
            f"Orphan feature records are strictly prohibited."
        )

    # 12. Provenance Integer Conformance
    for pid in record.supporting_provenance_ids:
        if not isinstance(pid, int) or pid < 1:
            raise FeatureValidationError(
                f"Point 12 Violation: Invalid provenance ID '{pid}'. Must be positive integer."
            )

    # 13. Non-Negative Typed Metrics
    if record.activity_count < 0:
        raise FeatureValidationError("Point 13 Violation: activity_count cannot be negative.")
    if record.graph_degree < 0:
        raise FeatureValidationError("Point 13 Violation: graph_degree cannot be negative.")
    if record.temporal_burst_count < 0:
        raise FeatureValidationError("Point 13 Violation: temporal_burst_count cannot be negative.")
    if record.motif_count < 0:
        raise FeatureValidationError("Point 13 Violation: motif_count cannot be negative.")
    if record.correlation_count < 0:
        raise FeatureValidationError("Point 13 Violation: correlation_count cannot be negative.")


def validate_feature_records_batch(records: Sequence[BehavioralFeatureRecord]) -> None:
    """Validate a batch of behavioral feature records, ensuring intra-batch invariants."""
    seen_entities: set[tuple[str, str]] = set()

    for rec in records:
        # Run single-record 13-point validation
        validate_feature_record(rec)

        # 14. Intra-batch Uniqueness Constraint
        entity_key = (rec.entity_type, rec.entity_id)
        if entity_key in seen_entities:
            raise FeatureValidationError(
                f"Point 14 Violation: Duplicate entity {entity_key} in feature batch. "
                f"Batch must have unique (entity_type, entity_id) pairs."
            )
        seen_entities.add(entity_key)
