"""Phase 1 synthetic dataset compatibility verification.

SIH 26146 — NTRO
"""

from pathlib import Path
import pytest
from app.ingestion.orchestrator import IngestionPipeline

GENERATED_DIR = Path("data/generated")


@pytest.mark.skipif(not (GENERATED_DIR / "observations.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_observations():
    obs_file = GENERATED_DIR / "observations.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(obs_file)

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 200
    assert len(result.valid_records) == result.manifest.valid_records

    # Check zero ground-truth leakage
    for r in result.valid_records:
        d = r.model_dump()
        assert "scenario_id" not in d
        assert "behavioral_label" not in d


@pytest.mark.skipif(not (GENERATED_DIR / "transactions.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_transactions():
    tx_file = GENERATED_DIR / "transactions.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(tx_file, schema_override="transaction")

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 200

    for r in result.valid_records:
        assert not hasattr(r, "scenario_id")


@pytest.mark.skipif(not (GENERATED_DIR / "network_observations.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_network_observations():
    net_file = GENERATED_DIR / "network_observations.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(net_file, schema_override="network_observation")

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 250

    for r in result.valid_records:
        assert not hasattr(r, "scenario_id")


@pytest.mark.skipif(not (GENERATED_DIR / "addresses.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_addresses():
    addr_file = GENERATED_DIR / "addresses.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(addr_file, schema_override="address")

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 300


@pytest.mark.skipif(not (GENERATED_DIR / "transaction_inputs.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_transaction_inputs():
    in_file = GENERATED_DIR / "transaction_inputs.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(in_file, schema_override="transaction_input")

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 400


@pytest.mark.skipif(not (GENERATED_DIR / "transaction_outputs.csv").exists(), reason="Phase 1 generated datasets not present")
def test_ingest_phase1_transaction_outputs():
    out_file = GENERATED_DIR / "transaction_outputs.csv"
    pipeline = IngestionPipeline()
    result = pipeline.ingest_file(out_file, schema_override="transaction_output")

    assert result.manifest.status == "SUCCESS"
    assert result.manifest.quarantined_records == 0
    assert result.manifest.valid_records > 500
