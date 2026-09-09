"""Authoritative XML format adapter with strict XXE and entity expansion defense.

SIH 26146 — NTRO
"""

import io
from pathlib import Path
from typing import Any, BinaryIO, Dict, Iterator, TextIO, Union
import defusedxml.ElementTree as DefusedET
from defusedxml.common import DTDForbidden, EntitiesForbidden, ExternalReferenceForbidden
from xml.etree.ElementTree import ParseError

from app.ingestion.adapters.base import BaseAdapter
from app.ingestion.config import IngestionConfig, DEFAULT_INGESTION_CONFIG
from app.ingestion.exceptions import (
    FileResourceLimitExceeded,
    MalformedInputSyntaxError,
    XMLSecurityViolationError,
)
from app.ingestion.models.raw import RawParsedRecord


class XMLAdapter(BaseAdapter):
    """Authoritative XML adapter utilizing defusedxml with memory-bounded streaming."""

    def __init__(self, config: IngestionConfig = DEFAULT_INGESTION_CONFIG) -> None:
        super().__init__(config)

    def parse_file(self, file_path: Path) -> Iterator[RawParsedRecord]:
        """Read XML with size checks and stream elements safely."""
        size = file_path.stat().st_size
        if size > self.config.max_file_size_bytes:
            raise FileResourceLimitExceeded(
                f"XML file size {size} bytes exceeds maximum configured threshold {self.config.max_file_size_bytes} bytes"
            )

        with open(file_path, "rb") as f:
            yield from self.parse_stream(f)

    def parse_stream(self, stream: Union[BinaryIO, TextIO]) -> Iterator[RawParsedRecord]:
        """Stream XML elements using defusedxml.ElementTree.iterparse with strict security.

        Security Configuration:
        - forbid_dtd=True: Rejects any DTD or DOCTYPE definition (DTDForbidden).
        - forbid_entities=True: Rejects entity declarations (EntitiesForbidden).
        - forbid_external=True: Rejects external entity resolution (ExternalReferenceForbidden).
        - elem.clear(): Releases memory immediately to prevent DOM memory bloat.
        """
        # Ensure binary stream for defusedxml iterparse
        if isinstance(stream, io.StringIO):
            bin_stream = io.BytesIO(stream.getvalue().encode(self.config.default_encoding))
        elif isinstance(stream, io.TextIOBase):
            content = stream.read()
            bin_stream = io.BytesIO(content.encode(self.config.default_encoding) if isinstance(content, str) else content)
        else:
            bin_stream = stream

        try:
            context = DefusedET.iterparse(
                bin_stream,
                events=("end",),
                forbid_dtd=True,
                forbid_entities=True,
                forbid_external=True,
            )
        except (DTDForbidden, EntitiesForbidden, ExternalReferenceForbidden) as sec_err:
            raise XMLSecurityViolationError(
                f"XML security violation detected: {type(sec_err).__name__} - {sec_err}"
            ) from sec_err
        except ParseError as parse_err:
            raise MalformedInputSyntaxError(f"Malformed XML syntax: {parse_err}") from parse_err

        record_index = 1
        common_record_tags = {"record", "observation", "transaction", "input", "output", "address", "item"}
        container_tags = {"records", "observations", "transactions", "inputs", "outputs", "addresses", "root", "dataset", "feed"}

        try:
            for event, elem in context:
                # Strip XML namespace if present: {http://...}record -> record
                tag = elem.tag.split("}")[-1].lower() if "}" in elem.tag else elem.tag.lower()

                if tag in container_tags:
                    continue

                # Skip if element contains record elements as children
                has_record_children = any(
                    (c.tag.split("}")[-1].lower() in common_record_tags) for c in elem
                )
                if has_record_children:
                    continue

                is_record = tag in common_record_tags or len(elem) > 0

                if is_record:
                    raw_dict: Dict[str, Any] = {}

                    # Extract attributes
                    for attr_k, attr_v in elem.attrib.items():
                        clean_attr = attr_k.split("}")[-1] if "}" in attr_k else attr_k
                        raw_dict[clean_attr] = attr_v

                    # Extract child tags
                    for child in elem:
                        child_tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
                        raw_dict[child_tag] = child.text.strip() if child.text else ""

                    # If no child elements but text present
                    if not raw_dict and elem.text:
                        raw_dict["value"] = elem.text.strip()

                    snippet_parts = [f"{k}={v}" for k, v in list(raw_dict.items())[:8]]
                    raw_snippet = f"<{tag} " + " ".join(snippet_parts) + ">"
                    raw_snippet = raw_snippet[: self.config.quarantine_snippet_max_length]

                    yield RawParsedRecord(
                        record_index=record_index,
                        raw_data=raw_dict,
                        raw_snippet=raw_snippet,
                        physical_line=None,
                    )
                    record_index += 1

                    # Bounded memory: clear processed DOM element immediately
                    elem.clear()

        except (DTDForbidden, EntitiesForbidden, ExternalReferenceForbidden) as sec_err:
            raise XMLSecurityViolationError(
                f"XML security violation detected during streaming: {type(sec_err).__name__} - {sec_err}"
            ) from sec_err
        except ParseError as parse_err:
            raise MalformedInputSyntaxError(f"Malformed XML syntax during streaming: {parse_err}") from parse_err
