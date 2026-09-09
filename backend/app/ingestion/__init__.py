"""Phase 2: Offline-First Format-Agnostic Ingestion & Data Quality Pipeline.

SIH 26146 — NTRO
"""

from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.detector import detect_format
from app.ingestion.exceptions import (
    IngestionError,
    UnsupportedFormatError,
    FileResourceLimitExceeded,
    MalformedInputSyntaxError,
    XMLSecurityViolationError,
    SchemaMappingError,
    QuarantineError,
)
from app.ingestion.models import (
    RecordProvenance,
    IngestionRunManifest,
    QuarantinedRecord,
    ValidationCategory,
    ErrorCode,
    RawParsedRecord,
    CanonicalRecord,
    CanonicalUnifiedObservation,
    CanonicalTransaction,
    CanonicalTransactionInput,
    CanonicalTransactionOutput,
    CanonicalNetworkObservation,
    CanonicalAddress,
)
from app.ingestion.orchestrator import IngestionPipeline, IngestionResult

__all__ = [
    "IngestionPipeline",
    "IngestionResult",
    "IngestionConfig",
    "DEFAULT_INGESTION_CONFIG",
    "detect_format",
    "IngestionError",
    "UnsupportedFormatError",
    "FileResourceLimitExceeded",
    "MalformedInputSyntaxError",
    "XMLSecurityViolationError",
    "SchemaMappingError",
    "QuarantineError",
    "RecordProvenance",
    "IngestionRunManifest",
    "QuarantinedRecord",
    "ValidationCategory",
    "ErrorCode",
    "RawParsedRecord",
    "CanonicalRecord",
    "CanonicalUnifiedObservation",
    "CanonicalTransaction",
    "CanonicalTransactionInput",
    "CanonicalTransactionOutput",
    "CanonicalNetworkObservation",
    "CanonicalAddress",
]
