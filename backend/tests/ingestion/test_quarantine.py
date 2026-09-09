"""Tests for quarantine manager and diagnostic export.

SIH 26146 — NTRO
"""

import json
from pathlib import Path
from app.ingestion.models.quarantine import ErrorCode, ValidationCategory
from app.ingestion.quarantine.manager import QuarantineManager
from app.ingestion.validators.base import ValidationDefect


def test_quarantine_recording(tmp_path: Path):
    mgr = QuarantineManager()
    defect = ValidationDefect(
        category=ValidationCategory.STRUCTURAL,
        error_code=ErrorCode.ERR_PORT_OUT_OF_BOUNDS,
        message="Port 70000 exceeds 65535",
        field_name="src_port",
    )

    rec = mgr.record_defect(
        defect=defect,
        source_file_sha256="hash123",
        source_file_name="evidence.csv",
        source_record_index=15,
        source_record_identifier="obs_15",
        raw_snippet="src_ip=1.1.1.1,src_port=70000",
    )

    assert mgr.total_quarantined == 1
    assert rec.error_code == ErrorCode.ERR_PORT_OUT_OF_BOUNDS
    assert rec.source_record_index == 15
    assert rec.source_file_name == "evidence.csv"
    assert mgr.error_summary[ErrorCode.ERR_PORT_OUT_OF_BOUNDS] == 1

    # Test export to JSON
    export_file = tmp_path / "quarantine_report.json"
    mgr.export_to_json(export_file)

    assert export_file.exists()
    with open(export_file, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert len(data) == 1
    assert data[0]["error_code"] == ErrorCode.ERR_PORT_OUT_OF_BOUNDS
