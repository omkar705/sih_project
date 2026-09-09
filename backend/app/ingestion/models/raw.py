"""Intermediate raw record representation produced by format adapters.

SIH 26146 — NTRO
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class RawParsedRecord:
    """Wrapper around a single parsed raw record before schema mapping and normalization."""

    record_index: int                       # 1-based investigator-facing record index
    raw_data: Dict[str, Any]                # Raw dictionary extracted by adapter
    raw_snippet: str                        # Raw string snippet for hashing and provenance
    physical_line: Optional[int] = None     # Optional 1-based line number for CSV/NDJSON
