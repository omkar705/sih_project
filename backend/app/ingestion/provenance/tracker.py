"""Provenance tracking and cryptographic hashing engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import hashlib
import json
from pathlib import Path
from typing import List
import unicodedata

from app.ingestion.models.canonical import CanonicalRecord
from app.ingestion.models.provenance import RecordProvenance


class ProvenanceTracker:
    """Computes cryptographic hashes and builds deterministic provenance artifacts."""

    @staticmethod
    def compute_file_sha256(file_path: Path) -> str:
        """Compute SHA-256 digest of source file in 64KB chunks (read-only mode)."""
        sha = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                sha.update(chunk)
        return sha.hexdigest()

    @staticmethod
    def compute_record_hash(raw_snippet: str) -> str:
        """Compute SHA-256 digest of raw record snippet string (NFC normalized UTF-8)."""
        normalized = unicodedata.normalize("NFC", raw_snippet.strip())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    @staticmethod
    def create_record_provenance(
        source_file_sha256: str,
        source_file_name: str,
        source_record_index: int,
        raw_snippet: str,
    ) -> RecordProvenance:
        """Instantiate deterministic, evidence-derived RecordProvenance."""
        rec_hash = ProvenanceTracker.compute_record_hash(raw_snippet)
        return RecordProvenance(
            source_file_sha256=source_file_sha256,
            source_file_name=source_file_name,
            source_record_index=source_record_index,
            source_record_hash=rec_hash,
        )

    @staticmethod
    def compute_canonical_dataset_hash(records: List[CanonicalRecord]) -> str:
        """Compute deterministic SHA-256 hash over an ordered list of canonical records.

        Guarantees:
        - Fixed field ordering (sort_keys=True)
        - Deterministic JSON encoding (separators=(',', ':'), ensure_ascii=False)
        - Stable Unicode normalization (NFC)
        - Strictly independent of run_id or operational timestamps
        - Integer satoshis and formatted BTC values eliminate floating-point drift
        """
        if not records:
            return hashlib.sha256(b"EMPTY_DATASET").hexdigest()

        # Sort records by their deterministic source_record_index to guarantee order
        sorted_records = sorted(records, key=lambda r: r.provenance.source_record_index)
        
        # Serialize each deterministic dictionary
        serialized_items = [r.to_deterministic_dict() for r in sorted_records]
        json_bytes = json.dumps(
            serialized_items,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")

        return hashlib.sha256(json_bytes).hexdigest()
