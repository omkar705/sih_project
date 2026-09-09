"""Custom exception hierarchy for Phase 2 ingestion operations.

SIH 26146 — NTRO
"""


class IngestionError(Exception):
    """Base exception for all ingestion pipeline errors."""


class UnsupportedFormatError(IngestionError):
    """Raised when an unrecognized, binary, or unsupported file format is encountered."""


class FileResourceLimitExceeded(IngestionError):
    """Raised when an input file or stream exceeds maximum configured resource bounds."""


class MalformedInputSyntaxError(IngestionError):
    """Raised when an input file contains unrecoverable syntax/encoding defects."""


class XMLSecurityViolationError(IngestionError):
    """Raised when XML input contains forbidden DTDs, external entity references, or entity bombs."""


class SchemaMappingError(IngestionError):
    """Raised when raw headers/keys cannot be mapped to any known canonical schema family."""


class QuarantineError(IngestionError):
    """Raised when an unhandled defect occurs inside the quarantine manager."""
