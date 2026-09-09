"""Configuration settings and resource limits for the ingestion pipeline.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class IngestionConfig:
    """Configurable parameters, thresholds, and resource constraints for ingestion."""

    max_file_size_bytes: int = 100 * 1024 * 1024  # 100 MB default boundary
    max_record_count: int = 500_000               # Bounded batch size limit
    max_line_length_bytes: int = 1024 * 1024      # 1 MB max single row/element
    quarantine_snippet_max_length: int = 256      # Truncate raw snippet in quarantine
    default_encoding: str = "utf-8"
    supported_formats: List[str] = field(
        default_factory=lambda: ["csv", "tsv", "json", "jsonl", "ndjson", "xml"]
    )
    offline_strict: bool = True                   # Strict air-gap enforcement
    satoshi_ratio: int = 100_000_000              # 1 BTC = 10^8 satoshis
    value_conservation_epsilon_btc: float = 1e-6  # Max allowed rounding margin for balance check


DEFAULT_INGESTION_CONFIG = IngestionConfig()
