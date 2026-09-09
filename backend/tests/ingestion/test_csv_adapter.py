"""Tests for CSV format adapter.

SIH 26146 — NTRO
"""

import io
from app.ingestion.adapters.csv_adapter import CSVAdapter


def test_csv_adapter_standard_parsing(sample_csv_text):
    adapter = CSVAdapter()
    stream = io.StringIO(sample_csv_text)
    records = list(adapter.parse_stream(stream))

    assert len(records) == 2
    # Verify 1-based record index
    assert records[0].record_index == 1
    assert records[0].physical_line == 2
    assert records[0].raw_data["observation_id"] == "obs_001"
    assert records[0].raw_data["src_ip"] == "192.168.1.10"

    assert records[1].record_index == 2
    assert records[1].physical_line == 3
    assert records[1].raw_data["observation_id"] == "obs_002"


def test_csv_adapter_semicolon_dialect():
    csv_text = "txid;amount;fee\n7ebf86;1.5;0.0001\nb31718;2.0;0.0002\n"
    adapter = CSVAdapter()
    records = list(adapter.parse_stream(io.StringIO(csv_text)))

    assert len(records) == 2
    assert records[0].raw_data["txid"] == "7ebf86"
    assert records[0].raw_data["amount"] == "1.5"
    assert records[1].raw_data["fee"] == "0.0002"


def test_csv_adapter_tab_dialect():
    csv_text = "txid\tamount\tfee\n7ebf86\t1.5\t0.0001\n"
    adapter = CSVAdapter()
    records = list(adapter.parse_stream(io.StringIO(csv_text)))

    assert len(records) == 1
    assert records[0].raw_data["txid"] == "7ebf86"


def test_csv_adapter_bom_and_whitespace():
    # Includes UTF-8 BOM and leading/trailing whitespace
    csv_text = "\ufeff txid , amount , fee \n 7ebf86 , 1.5 , 0.0001 \n"
    adapter = CSVAdapter()
    records = list(adapter.parse_stream(io.StringIO(csv_text)))

    assert len(records) == 1
    assert "txid" in records[0].raw_data
    assert records[0].raw_data["txid"] == "7ebf86"
    assert records[0].raw_data["amount"] == "1.5"
