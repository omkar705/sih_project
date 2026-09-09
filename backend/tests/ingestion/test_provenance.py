"""Tests for provenance tracking and two-layer separation.

SIH 26146 — NTRO
"""

from pathlib import Path
from app.ingestion.models.canonical import CanonicalTransaction
from app.ingestion.models.provenance import RecordProvenance
from app.ingestion.provenance.tracker import ProvenanceTracker


def test_file_and_record_hashing(tmp_path: Path):
    test_file = tmp_path / "test.txt"
    test_file.write_text("sample evidence content", encoding="utf-8")

    file_hash = ProvenanceTracker.compute_file_sha256(test_file)
    assert len(file_hash) == 64

    rec_hash = ProvenanceTracker.compute_record_hash("sample evidence content")
    assert len(rec_hash) == 64


def test_record_provenance_immutability():
    """Verify that RecordProvenance contains strictly deterministic evidence-derived fields
    and does NOT contain run_id or execution timestamps.
    """
    prov = ProvenanceTracker.create_record_provenance(
        source_file_sha256="abc123sha",
        source_file_name="evidence.csv",
        source_record_index=1,
        raw_snippet="txid=123,amount=1.0",
    )

    prov_dict = prov.model_dump()
    assert "run_id" not in prov_dict
    assert "started_at" not in prov_dict
    assert "ingested_at" not in prov_dict
    assert prov.source_file_sha256 == "abc123sha"
    assert prov.source_record_index == 1


def test_canonical_dataset_hash_stability():
    prov = RecordProvenance(
        source_file_sha256="hashA",
        source_file_name="file.csv",
        source_record_index=1,
        source_record_hash="hashRec",
    )
    rec1 = CanonicalTransaction(
        txid="7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271",
        timestamp="2026-03-01T00:00:00Z",
        fee=0.0001,
        fee_satoshis=10000,
        total_input=1.0,
        total_input_satoshis=100000000,
        total_output=0.9999,
        total_output_satoshis=99990000,
        input_count=1,
        output_count=1,
        script_type="P2WPKH",
        provenance=prov,
    )

    hash1 = ProvenanceTracker.compute_canonical_dataset_hash([rec1])
    hash2 = ProvenanceTracker.compute_canonical_dataset_hash([rec1])

    # Bitwise identical hash
    assert hash1 == hash2
    assert len(hash1) == 64
