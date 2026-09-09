"""Quarantine data structures and error codes for isolating invalid evidence records.

SIH 26146 — NTRO
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ValidationCategory(str, Enum):
    """Hierarchical categories of data quality failure."""

    MALFORMED_INPUT = "MALFORMED_INPUT"
    SYNTACTIC = "SYNTACTIC"
    STRUCTURAL = "STRUCTURAL"
    SEMANTIC = "SEMANTIC"
    CROSS_RECORD = "CROSS_RECORD"


class ErrorCode:
    """Standardized machine-readable error codes."""

    # Malformed syntax / Security
    ERR_MALFORMED_CSV_SYNTAX = "ERR_MALFORMED_CSV_SYNTAX"
    ERR_MALFORMED_JSON_SYNTAX = "ERR_MALFORMED_JSON_SYNTAX"
    ERR_MALFORMED_XML_SYNTAX = "ERR_MALFORMED_XML_SYNTAX"
    ERR_XML_SECURITY_VIOLATION = "ERR_XML_SECURITY_VIOLATION"
    ERR_UNSUPPORTED_FORMAT = "ERR_UNSUPPORTED_FORMAT"

    # Syntactic / Mapping
    ERR_MISSING_REQUIRED_FIELD = "ERR_MISSING_REQUIRED_FIELD"
    ERR_INVALID_DATA_TYPE = "ERR_INVALID_DATA_TYPE"
    ERR_SCHEMA_MISMATCH = "ERR_SCHEMA_MISMATCH"

    # Structural
    ERR_INVALID_TIMESTAMP_FORMAT = "ERR_INVALID_TIMESTAMP_FORMAT"
    ERR_TIMESTAMP_OUT_OF_BOUNDS = "ERR_TIMESTAMP_OUT_OF_BOUNDS"
    ERR_INVALID_IP_SYNTAX = "ERR_INVALID_IP_SYNTAX"
    ERR_PORT_OUT_OF_BOUNDS = "ERR_PORT_OUT_OF_BOUNDS"
    ERR_INVALID_TXID_FORMAT = "ERR_INVALID_TXID_FORMAT"
    ERR_INVALID_BITCOIN_ADDRESS = "ERR_INVALID_BITCOIN_ADDRESS"
    ERR_INVALID_COUNTRY_CODE = "ERR_INVALID_COUNTRY_CODE"
    ERR_INVALID_ASN = "ERR_INVALID_ASN"

    # Semantic
    ERR_NEGATIVE_AMOUNT = "ERR_NEGATIVE_AMOUNT"
    ERR_NEGATIVE_FEE = "ERR_NEGATIVE_FEE"
    ERR_VALUE_CONSERVATION_VIOLATED = "ERR_VALUE_CONSERVATION_VIOLATED"
    ERR_INCONSISTENT_TIMESTAMPS = "ERR_INCONSISTENT_TIMESTAMPS"

    # Cross-Record / Batch
    ERR_DUPLICATE_RECORD = "ERR_DUPLICATE_RECORD"


class QuarantinedRecord(BaseModel):
    """Isolated record containing structured diagnostics explaining validation rejection.

    Preserves source identity and bounded raw snippet without leaking secrets.
    """

    quarantine_id: str = Field(..., description="Unique UUID4 assigned to this quarantine event")
    source_file_sha256: str = Field(
        ..., description="SHA-256 digest of the source evidence file"
    )
    source_file_name: str = Field(
        ..., description="Basename / identifier of the source evidence file"
    )
    source_record_index: Optional[int] = Field(
        None,
        ge=1,
        description="1-based investigator-facing record index (if row/item was identified)",
    )
    source_record_identifier: Optional[str] = Field(
        None, description="Primary domain key if discernible (e.g. TXID, observation_id)"
    )
    validation_category: ValidationCategory = Field(
        ..., description="Category of the failed validation tier"
    )
    error_code: str = Field(
        ..., description="Machine-readable error code identifying the failure reason"
    )
    error_message: str = Field(
        ..., description="Human-readable explanation of why the record was rejected"
    )
    field_name: Optional[str] = Field(
        None, description="Offending field/column name when applicable"
    )
    raw_record_snippet: str = Field(
        ..., description="Bounded and sanitized snippet of raw source record"
    )
    is_fatal: bool = Field(
        default=False,
        description="True if error caused an unrecoverable batch abort (e.g. malformed XML)",
    )
    quarantined_at: str = Field(
        ..., description="Timestamp when quarantine was recorded (ISO-8601 UTC)"
    )
