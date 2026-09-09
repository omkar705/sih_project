"""Format detection for evidence files and streams.

SIH 26146 — NTRO
"""

import io
from pathlib import Path
from typing import BinaryIO, TextIO, Union
from app.ingestion.exceptions import UnsupportedFormatError


def detect_format(source: Union[Path, str, BinaryIO, TextIO]) -> str:
    """Determine file format (csv, json, ndjson, xml) from extension or content sniffing.

    Raises:
        UnsupportedFormatError if the format cannot be identified or is an unsupported binary.
    """
    # 1. Check path extension if Path or str path
    path_obj: Union[Path, None] = None
    if isinstance(source, (Path, str)):
        try:
            p = Path(source)
            if p.exists() and p.is_file():
                path_obj = p
                ext = p.suffix.lower().lstrip(".")
                if ext in ("csv", "tsv"):
                    return "csv"
                if ext in ("jsonl", "ndjson"):
                    return "ndjson"
                if ext == "json":
                    # Peek to see if top-level array or ndjson
                    with open(p, "rb") as f:
                        header = f.read(1024).strip()
                        if header.startswith(b"["):
                            return "json"
                        elif header.startswith(b"{"):
                            return "ndjson" if b"\n" in header else "json"
                if ext == "xml":
                    return "xml"
        except Exception:
            pass

    # 2. Content-based magic byte sniffing
    sample_bytes = b""
    if path_obj is not None:
        with open(path_obj, "rb") as f:
            sample_bytes = f.read(2048)
    elif isinstance(source, (io.BufferedReader, io.BytesIO)):
        pos = source.tell()
        sample_bytes = source.read(2048)
        source.seek(pos)
    elif isinstance(source, (io.StringIO, io.TextIOBase)):
        pos = source.tell()
        sample_text = source.read(2048)
        source.seek(pos)
        sample_bytes = sample_text.encode("utf-8", errors="replace")
    elif isinstance(source, str):
        sample_bytes = source[:2048].encode("utf-8", errors="replace")

    stripped = sample_bytes.strip()
    if not stripped:
        raise UnsupportedFormatError("Input source is empty")

    # Reject non-text / executable binary formats early
    # Null bytes or ELF / PE / ZIP signatures indicate binary data
    if b"\x00" in stripped[:512] or stripped.startswith((b"PK\x03\x04", b"\x7fELF", b"MZ")):
        raise UnsupportedFormatError("Binary or executable format is not supported")

    # Detect XML
    if stripped.startswith(b"<?xml") or (stripped.startswith(b"<") and b">" in stripped):
        return "xml"

    # Detect JSON array vs NDJSON
    if stripped.startswith(b"["):
        return "json"
    if stripped.startswith(b"{"):
        return "ndjson" if b"\n" in stripped else "json"

    # Detect CSV / Delimited
    text_sample = stripped.decode("utf-8", errors="replace")
    first_line = text_sample.split("\n", 1)[0]
    if any(sep in first_line for sep in [",", ";", "\t", "|"]):
        return "csv"

    # If extension was available, trust extension as fallback
    if path_obj is not None and path_obj.suffix:
        ext = path_obj.suffix.lower().lstrip(".")
        if ext in ("csv", "tsv", "json", "jsonl", "ndjson", "xml"):
            return "ndjson" if ext in ("jsonl", "ndjson") else ext

    raise UnsupportedFormatError(f"Could not determine valid format for input source (sample: {stripped[:64]!r})")
