"""CSV and TSV format adapter with dialect detection and row-level tracking.

SIH 26146 — NTRO
"""

import csv
import io
from pathlib import Path
from typing import BinaryIO, Iterator, List, TextIO, Union
from app.ingestion.adapters.base import BaseAdapter
from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.exceptions import MalformedInputSyntaxError
from app.ingestion.models.raw import RawParsedRecord


class CSVAdapter(BaseAdapter):
    """Adapter for delimited text formats (CSV, TSV, pipe-delimited)."""

    def __init__(self, config: IngestionConfig = DEFAULT_INGESTION_CONFIG) -> None:
        super().__init__(config)

    def parse_file(self, file_path: Path) -> Iterator[RawParsedRecord]:
        """Read CSV from file path in read-only binary mode and decode safely."""
        with open(file_path, "rb") as f:
            yield from self.parse_stream(f)

    def parse_stream(self, stream: Union[BinaryIO, TextIO]) -> Iterator[RawParsedRecord]:
        """Parse stream yielding 1-based investigator-facing records."""
        # Wrap binary stream in TextIOWrapper if needed
        if isinstance(stream, io.BufferedReader) or hasattr(stream, "readinto"):
            text_stream = io.TextIOWrapper(stream, encoding=self.config.default_encoding, errors="replace")
        elif isinstance(stream, io.BytesIO):
            text_stream = io.StringIO(stream.getvalue().decode(self.config.default_encoding, errors="replace"))
        else:
            text_stream = stream  # Already text stream

        # Read first 8KB to sniff dialect
        sample = text_stream.read(8192)
        if not sample.strip():
            return  # Empty file

        delimiter = ","
        try:
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(sample, delimiters=[",", ";", "\t", "|"])
            delimiter = dialect.delimiter
        except Exception:
            # Fallback to comma or inspect first line
            first_line = sample.split("\n", 1)[0]
            if "\t" in first_line:
                delimiter = "\t"
            elif ";" in first_line:
                delimiter = ";"
            elif "|" in first_line:
                delimiter = "|"

        # Reset stream pointer
        text_stream.seek(0)

        reader = csv.reader(text_stream, delimiter=delimiter)
        try:
            header_row: List[str] = next(reader)
        except StopIteration:
            return
        except Exception as e:
            raise MalformedInputSyntaxError(f"Failed to read CSV header: {e}") from e

        # Clean headers: strip whitespace, handle UTF-8 BOM
        headers = [h.replace("\ufeff", "").strip() for h in header_row]

        record_index = 1
        physical_line = 1

        for row in reader:
            physical_line += 1
            if not row or all(not str(c).strip() for c in row):
                continue  # Skip blank lines

            # Pad or trim row to match headers
            if len(row) < len(headers):
                row = list(row) + [""] * (len(headers) - len(row))
            elif len(row) > len(headers):
                row = row[: len(headers)]

            raw_dict = {headers[i]: row[i].strip() for i in range(len(headers))}
            raw_snippet = delimiter.join(row[:10])[: self.config.quarantine_snippet_max_length]

            yield RawParsedRecord(
                record_index=record_index,
                raw_data=raw_dict,
                raw_snippet=raw_snippet,
                physical_line=physical_line,
            )
            record_index += 1
