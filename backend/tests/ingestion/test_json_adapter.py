"""Tests for JSON and NDJSON adapter.

SIH 26146 — NTRO
"""

import io
import pytest
from app.ingestion.adapters.json_adapter import JSONAdapter
from app.ingestion.exceptions import MalformedInputSyntaxError


def test_json_array_parsing(sample_json_array_text):
    adapter = JSONAdapter()
    records = list(adapter.parse_stream(io.StringIO(sample_json_array_text)))

    assert len(records) == 1
    assert records[0].record_index == 1
    assert records[0].raw_data["observation_id"] == "obs_json_01"
    assert records[0].raw_data["total_amount"] == 0.45


def test_ndjson_line_by_line_parsing(sample_ndjson_text):
    adapter = JSONAdapter()
    records = list(adapter.parse_stream(io.StringIO(sample_ndjson_text)))

    assert len(records) == 2
    assert records[0].record_index == 1
    assert records[0].physical_line == 1
    assert records[0].raw_data["observation_id"] == "obs_nd_01"

    assert records[1].record_index == 2
    assert records[1].physical_line == 2
    assert records[1].raw_data["observation_id"] == "obs_nd_02"


def test_malformed_json_syntax():
    adapter = JSONAdapter()
    broken_json = '{"observation_id": "bad_json", "timestamp": }'
    with pytest.raises(MalformedInputSyntaxError):
        list(adapter.parse_stream(io.StringIO(broken_json)))
