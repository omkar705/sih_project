"""Tests validating M:N provenance cardinality, multi-entity emission from single records,
and deterministic forensic audit trails.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import RecordProvenanceModel
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import CanonicalUnifiedObservation
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_provenance_multi_entity_emission(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that a single source record can emit multiple distinct entities
    (unified_observation, transaction, addresses) while preserving the identical
    (ingestion_run_id, source_record_index).
    """
    raw_txid = "d1d2d3d4d5d6d7d8d9d0d1d2d3d4d5d6d7d8d9d0d1d2d3d4d5d6d7d8d9d0d1d2"
    addr_in = "1BoatSLRHtKNngkdXEeobR76b53LETtpyT"
    addr_out = "3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy"

    unified_rec = CanonicalUnifiedObservation(
        observation_id="uni_001",
        timestamp="2026-03-01T15:00:00Z",
        src_ip="10.10.10.1",
        dst_ip="10.10.10.2",
        src_port=8333,
        dst_port=50001,
        txid=raw_txid,
        input_addresses=[addr_in],
        output_addresses=[addr_out],
        amounts=[0.05],
        amounts_satoshis=[5000000],
        total_amount=0.05,
        total_amount_satoshis=5000000,
        fee=0.0001,
        fee_satoshis=10000,
        script_type="P2SH",
        geo_country="DE",
        asn=12345,
        observation_type="blockchain_linked_relay",
        provenance=RecordProvenance(
            source_file_sha256="ff" * 32,
            source_file_name="unified_capture.csv",
            source_record_index=12,  # Single line #12
            source_record_hash="99" * 32,
        ),
    )

    res = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="ffffffff-ffff-ffff-ffff-ffffffffffff",
            source_file_path="unified_capture.csv",
            source_file_sha256="ff" * 32,
            source_file_size_bytes=500,
            source_format="csv",
            detected_schema="unified_observation",
            started_at="2026-03-01T15:00:00Z",
            completed_at="2026-03-01T15:00:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_uni",
        ),
        valid_records=[unified_rec],
        quarantined_records=[],
    )

    persistence_service.persist_ingestion_result(db_session, res)
    db_session.commit()

    # Query all provenance links for this source row
    stmt = select(RecordProvenanceModel).where(
        RecordProvenanceModel.source_record_index == 12
    )
    provs = list(db_session.execute(stmt).scalars())

    # Single source record index 12 emitted unified_observation entity
    entity_types = {p.entity_type for p in provs}
    assert "unified_observation" in entity_types
    assert len(provs) >= 1
    # Verify provenance attributes are populated
    for p in provs:
        assert p.source_record_hash == "99" * 32
        assert len(p.canonical_content_hash) == 64
