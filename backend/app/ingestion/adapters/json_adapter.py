"""JSON and NDJSON/JSONL format adapter distinguishing line-by-line and bounded array processing.

SIH 26146 — NTRO
"""

import io
import json
from pathlib import Path
from typing import BinaryIO, Iterator, TextIO, Union
from app.ingestion.adapters.base import BaseAdapter
from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.exceptions import MalformedInputSyntaxError, FileResourceLimitExceeded
from app.ingestion.models.raw import RawParsedRecord


class JSONAdapter(BaseAdapter):
    """Adapter supporting both line-by-line NDJSON and bounded JSON arrays."""

    def __init__(self, config: IngestionConfig = DEFAULT_INGESTION_CONFIG) -> None:
        super().__init__(config)

    def parse_file(self, file_path: Path) -> Iterator[RawParsedRecord]:
        """Read and parse JSON / NDJSON from file path with resource bound checks."""
        size = file_path.stat().st_size
        if size > self.config.max_file_size_bytes:
            raise FileResourceLimitExceeded(
                f"File size {size} bytes exceeds maximum configured threshold {self.config.max_file_size_bytes} bytes"
            )

        with open(file_path, "rb") as f:
            yield from self.parse_stream(f)

    def parse_stream(self, stream: Union[BinaryIO, TextIO]) -> Iterator[RawParsedRecord]:
        """Auto-detect NDJSON vs JSON Array and yield 1-based investigator-facing records."""
        if isinstance(stream, io.BufferedReader) or hasattr(stream, "readinto"):
            text_stream = io.TextIOWrapper(stream, encoding=self.config.default_encoding, errors="replace")
        elif isinstance(stream, io.BytesIO):
            text_stream = io.StringIO(stream.getvalue().decode(self.config.default_encoding, errors="replace"))
        else:
            text_stream = stream

        # Peek first non-whitespace character to distinguish JSON Array from NDJSON
        first_char = ""
        while True:
            char = text_stream.read(1)
            if not char:
                break
            if not char.isspace():
                first_char = char
                break

        if not first_char:
            return  # Empty content

        text_stream.seek(0)

        if first_char == "[":
            # 1. Bounded JSON Array parsing
            yield from self._parse_json_array(text_stream)
        else:
            # 2. Line-by-line NDJSON parsing
            yield from self._parse_ndjson(text_stream)

    def _parse_json_array(self, text_stream: TextIO) -> Iterator[RawParsedRecord]:
        """Bounded in-memory parsing of top-level JSON array."""
        try:
            payload = json.load(text_stream)
        except Exception as e:
            raise MalformedInputSyntaxError(f"Malformed JSON array syntax: {e}") from e

        if not isinstance(payload, list):
            raise MalformedInputSyntaxError(
                f"Expected top-level JSON array ([...]), got: {type(payload).__name__}"
            )

        record_index = 1
        for item in payload:
            if not isinstance(item, dict):
                # Wrap scalar or ignore
                item_dict = {"value": item}
            else:
                item_dict = item

            snippet = json.dumps(item_dict, ensure_ascii=False)[: self.config.quarantine_snippet_max_length]
            yield RawParsedRecord(
                record_index=record_index,
                raw_data=item_dict,
                raw_snippet=snippet,
                physical_line=None,
            )
            record_index += 1

    def _parse_ndjson(self, text_stream: TextIO) -> Iterator[RawParsedRecord]:
        """Line-by-line processing of NDJSON / JSON Lines."""
        record_index = 1
        physical_line = 0

        for line in text_stream:
            physical_line += 1
            stripped = line.strip()
            if not stripped:
                continue

            try:
                item = json.loads(stripped)
            except Exception as e:
                raise MalformedInputSyntaxError(
                    f"Malformed JSON syntax on line {physical_line}: {e}"
                ) from e

            if not isinstance(item, dict):
                item_dict = {"value": item}
            else:
                item_dict = item

            snippet = stripped[: self.config.quarantine_snippet_max_length]
            yield RawParsedRecord(
                record_index=record_index,
                raw_data=item_dict,
                raw_snippet=snippet,
                physical_line=physical_line,
            )
            record_index += 1
