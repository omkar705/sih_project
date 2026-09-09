"""Base adapter interface for format parsers.

SIH 26146 — NTRO
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import BinaryIO, Iterator, TextIO, Union
from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.models.raw import RawParsedRecord


class BaseAdapter(ABC):
    """Abstract format adapter for parsing raw evidence files into raw record streams."""

    def __init__(self, config: IngestionConfig = DEFAULT_INGESTION_CONFIG) -> None:
        self.config = config

    @abstractmethod
    def parse_file(self, file_path: Path) -> Iterator[RawParsedRecord]:
        """Iteratively parse file at file_path into RawParsedRecord objects."""

    @abstractmethod
    def parse_stream(self, stream: Union[BinaryIO, TextIO]) -> Iterator[RawParsedRecord]:
        """Iteratively parse open text or binary stream into RawParsedRecord objects."""
