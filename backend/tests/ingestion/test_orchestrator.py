"""End-to-end ingestion pipeline and strict offline enforcement tests.

SIH 26146 — NTRO
"""

from pathlib import Path
import socket
from typing import Generator
import pytest

from app.ingestion.orchestrator import IngestionPipeline


@pytest.fixture
def enforce_strict_offline_airgap(monkeypatch) -> Generator[None, None, None]:
    """Monkeypatch socket creation to unconditionally abort on any external network attempt."""
    def _prohibit_network(*args, **kwargs):
        raise RuntimeError("AIR-GAP VIOLATION: Ingestion pipeline attempted an external network call!")

    monkeypatch.setattr(socket, "create_connection", _prohibit_network)
    monkeypatch.setattr(socket.socket, "connect", _prohibit_network)
    yield


def test_end_to_end_csv_ingestion(tmp_path: Path, sample_csv_text: str, enforce_strict_offline_airgap):
    test_file = tmp_path / "valid_observations.csv"
    test_file.write_text(sample_csv_text, encoding="utf-8")

    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(test_file)

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.valid_records == 2
    assert result.manifest.quarantined_records == 0
    assert len(result.valid_records) == 2


def test_end_to_end_json_array_ingestion(tmp_path: Path, sample_json_array_text: str, enforce_strict_offline_airgap):
    test_file = tmp_path / "valid_observations.json"
    test_file.write_text(sample_json_array_text, encoding="utf-8")

    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(test_file)

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.valid_records == 1
    assert result.manifest.quarantined_records == 0


def test_end_to_end_ndjson_ingestion(tmp_path: Path, sample_ndjson_text: str, enforce_strict_offline_airgap):
    test_file = tmp_path / "valid_observations.ndjson"
    test_file.write_text(sample_ndjson_text, encoding="utf-8")

    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(test_file)

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.valid_records == 2
    assert result.manifest.quarantined_records == 0


def test_end_to_end_xml_ingestion(tmp_path: Path, sample_xml_text: str, enforce_strict_offline_airgap):
    test_file = tmp_path / "valid_observations.xml"
    test_file.write_text(sample_xml_text, encoding="utf-8")

    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(test_file)

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.valid_records == 1
    assert result.manifest.quarantined_records == 0


def test_mixed_valid_and_quarantined_records(tmp_path: Path, enforce_strict_offline_airgap):
    """Verify non-destructive quarantine: valid records are emitted while invalid records are isolated."""
    mixed_csv = """observation_id,timestamp,src_ip,dst_ip,src_port,dst_port,txid,total_amount,fee,geo_country,asn,observation_type
obs_good_1,2026-03-01T01:00:00Z,192.168.1.10,10.0.0.1,50000,8333,7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271,0.5,0.0001,US,20473,blockchain_linked_relay
obs_bad_ip,2026-03-01T01:05:00Z,999.999.999.999,10.0.0.1,50000,8333,7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271,0.5,0.0001,US,20473,blockchain_linked_relay
obs_good_2,2026-03-01T01:10:00Z,192.168.1.12,10.0.0.1,50002,8333,b317180d0a59035db992a6cace1b8121d1d1153c2ade768d3f32288d1c72517f,0.25,0.0001,US,20473,blockchain_linked_relay
"""
    test_file = tmp_path / "mixed.csv"
    test_file.write_text(mixed_csv, encoding="utf-8")

    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(test_file)

    assert result.manifest.status == "PARTIAL_SUCCESS"
    assert result.manifest.valid_records == 2
    assert result.manifest.quarantined_records == 1
    assert len(result.quarantined_records) == 1
    assert result.quarantined_records[0].error_code == "ERR_INVALID_IP_SYNTAX"
    assert result.quarantined_records[0].source_record_index == 2
