"""Tier 1: Syntactic validation checking required fields and nullability per record family.

SIH 26146 — NTRO
"""

from typing import Any, Dict, Set
from app.ingestion.models.quarantine import ErrorCode, ValidationCategory
from app.ingestion.validators.base import BaseValidator, ValidationContext, ValidationResult

# Required fields per supported canonical record family
REQUIRED_FIELDS_BY_FAMILY: Dict[str, Set[str]] = {
    "unified_observation": {
        "timestamp",
        "src_ip",
        "dst_ip",
        "src_port",
        "dst_port",
        "total_amount",
        "fee",
        "geo_country",
        "asn",
    },
    "transaction": {
        "txid",
        "timestamp",
        "fee",
        "total_input",
        "total_output",
        "input_count",
        "output_count",
        "script_type",
    },
    "network_observation": {
        "observation_id",
        "timestamp",
        "src_ip",
        "dst_ip",
        "src_port",
        "dst_port",
        "geo_country",
        "asn",
    },
    "transaction_input": {
        "txid",
        "input_index",
        "address",
        "amount",
    },
    "transaction_output": {
        "txid",
        "output_index",
        "address",
        "amount",
        "script_type",
    },
    "address": {
        "address",
        "first_seen",
        "last_seen",
        "tx_count",
    },
}


class SyntacticValidator(BaseValidator):
    """Verifies that all non-nullable mandatory fields for the active record family are present and non-empty."""

    def validate(self, record_data: Dict[str, Any], context: ValidationContext) -> ValidationResult:
        result = ValidationResult()
        required_fields = REQUIRED_FIELDS_BY_FAMILY.get(context.record_family, set())

        for field_name in required_fields:
            val = record_data.get(field_name)
            if val is None or (isinstance(val, str) and not val.strip()):
                result.add_defect(
                    category=ValidationCategory.SYNTACTIC,
                    error_code=ErrorCode.ERR_MISSING_REQUIRED_FIELD,
                    message=f"Missing or null required field '{field_name}' for record family '{context.record_family}'",
                    field_name=field_name,
                )

        return result
