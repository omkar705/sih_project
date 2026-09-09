"""Tests for format detection module.

SIH 26146 — NTRO
"""

import io
import pytest
from app.ingestion.detector import detect_format
from app.ingestion.exceptions import UnsupportedFormatError


def test_detect_csv_from_content():
    content = "colA,colB,colC\nval1,val2,val3\n"
    assert detect_format(content) == "csv"


def test_detect_tsv_from_content():
    content = "colA\tcolB\tcolC\nval1\tval2\tval3\n"
    assert detect_format(content) == "csv"


def test_detect_json_array_from_content():
    content = '[{"a": 1}, {"a": 2}]'
    assert detect_format(content) == "json"


def test_detect_ndjson_from_content():
    content = '{"a": 1}\n{"a": 2}\n'
    assert detect_format(content) == "ndjson"


def test_detect_xml_from_content():
    content = '<?xml version="1.0"?><records><record><id>1</id></record></records>'
    assert detect_format(content) == "xml"


def test_detect_from_stream():
    stream = io.BytesIO(b'{"key": "val"}\n{"key": "val2"}')
    assert detect_format(stream) == "ndjson"


def test_reject_binary_executable():
    # ELF binary magic header
    elf_bytes = io.BytesIO(b"\x7fELF\x02\x01\x01\x00\x00\x00\x00\x00")
    with pytest.raises(UnsupportedFormatError, match="Binary or executable format"):
        detect_format(elf_bytes)


def test_reject_empty_source():
    with pytest.raises(UnsupportedFormatError, match="empty"):
        detect_format("")
