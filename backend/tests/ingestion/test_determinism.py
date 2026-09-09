"""Determinism and reproducibility verification across independent ingestion runs.

SIH 26146 — NTRO
"""

from pathlib import Path
import time
from app.ingestion.orchestrator import IngestionPipeline


def test_cross_run_determinism(tmp_path: Path, sample_csv_text: str):
    """Verify that processing the exact same file in two separate pipeline runs produces:
    1. Different run_ids and execution timestamps (operational metadata)
    2. Bitwise-identical canonical models and content
    3. Identical canonical_dataset_hash values
    """
    test_file = tmp_path / "evidence_reproducibility.csv"
    test_file.write_text(sample_csv_text, encoding="utf-8")

    pipeline = IngestionPipeline()

    # Execution Run A
    result_a = pipeline.ingest_file(test_file)
    time.sleep(0.01)  # Ensure clock delta for timestamps
    # Execution Run B
    result_b = pipeline.ingest_file(test_file)

    # 1. Operational metadata must differ
    assert result_a.manifest.run_id != result_b.manifest.run_id
    assert result_a.manifest.started_at != result_b.manifest.started_at

    # 2. Canonical records counts must match
    assert len(result_a.valid_records) == len(result_b.valid_records)
    assert len(result_a.valid_records) > 0

    # 3. Canonical records must be identical in content and order
    for rec_a, rec_b in zip(result_a.valid_records, result_b.valid_records):
        assert rec_a.to_deterministic_dict() == rec_b.to_deterministic_dict()
        assert rec_a.compute_canonical_hash() == rec_b.compute_canonical_hash()

    # 4. Canonical dataset hashes must be strictly identical
    assert result_a.manifest.canonical_dataset_hash == result_b.manifest.canonical_dataset_hash
    assert len(result_a.manifest.canonical_dataset_hash) == 64
