"""Provenance models establishing strict separation between deterministic evidence-derived
record provenance and run-specific operational execution telemetry.

SIH 26146 — NTRO
"""

from typing import Dict, Optional
from pydantic import BaseModel, Field


class RecordProvenance(BaseModel):
    """Deterministic, evidence-derived record provenance.

    Captures strictly immutable properties derived from the original evidence file.
    Does NOT contain run_id or execution timestamps, ensuring that re-ingesting the
    same file produces bitwise-identical canonical models and content hashes.
    """

    source_file_sha256: str = Field(
        ..., description="Cryptographic SHA-256 digest of the source evidence file"
    )
    source_file_name: str = Field(
        ..., description="Basename / identifier of the source evidence file"
    )
    source_record_index: int = Field(
        ...,
        ge=1,
        description="1-based investigator-facing record index within the source file",
    )
    source_record_hash: str = Field(
        ..., description="SHA-256 cryptographic digest of the raw source record string"
    )

    class Config:
        frozen = True


class IngestionRunManifest(BaseModel):
    """Run-specific operational manifest capturing execution metadata and batch telemetry.

    Separated from canonical records so operational runs remain uniquely auditable
    without altering canonical content reproducibility.
    """

    run_id: str = Field(..., description="Unique UUID4 assigned to this execution run")
    source_file_path: str = Field(..., description="Path or URI to source evidence file")
    source_file_sha256: str = Field(
        ..., description="SHA-256 digest of source evidence file"
    )
    source_file_size_bytes: int = Field(..., ge=0, description="Source file size in bytes")
    source_format: str = Field(..., description="Detected format: csv, json, ndjson, xml")
    detected_schema: str = Field(
        ..., description="Detected schema family (e.g. unified_observation, transaction)"
    )
    schema_version: str = Field(default="1.0.0", description="Canonical schema version")
    parser_version: str = Field(default="1.0.0", description="Ingestion parser version")
    started_at: str = Field(..., description="Processing start timestamp (ISO-8601 UTC)")
    completed_at: str = Field(..., description="Processing completion timestamp (ISO-8601 UTC)")
    duration_ms: float = Field(..., ge=0.0, description="Total execution duration in milliseconds")
    total_records: int = Field(..., ge=0, description="Total source records evaluated")
    valid_records: int = Field(..., ge=0, description="Successfully validated canonical records")
    quarantined_records: int = Field(..., ge=0, description="Total records isolated to quarantine")
    duplicate_records: int = Field(..., ge=0, description="Duplicate observations detected")
    status: str = Field(
        ..., description="Run status: SUCCESS, PARTIAL_SUCCESS, or FAILED"
    )
    canonical_dataset_hash: str = Field(
        ...,
        description="Deterministic SHA-256 hash of all valid canonical records in sequence",
    )
    validation_summary: Dict[str, int] = Field(
        default_factory=dict, description="Counts of validation defects by error code"
    )
    quarantine_manifest_path: Optional[str] = Field(
        None, description="Filesystem path to quarantine JSON file if exported"
    )
