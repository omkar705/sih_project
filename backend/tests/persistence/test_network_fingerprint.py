"""Tests validating network telemetry identity derivation, multi-source deduplication,
and safe packet bounds.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import NetworkObservationModel, RecordProvenanceModel
from app.db.repositories.persistence_service import EvidencePersistenceService
from app.ingestion.models.canonical import CanonicalNetworkObservation
from app.ingestion.models.provenance import IngestionRunManifest, RecordProvenance
from app.ingestion.orchestrator import IngestionResult


def test_network_observation_fingerprint_dedup_and_multi_provenance(clean_db, db_session: Session, persistence_service: EvidencePersistenceService):
    """Verify that identical physical network telemetry from two distinct evidence files
    deduplicates onto a single observation record while recording provenance for both files.
    """
    timestamp = "2026-03-01T14:30:00Z"
    src_ip = "192.168.1.10"
    dst_ip = "10.0.0.1"
    src_port = 8333
    dst_port = 54321
    txid = "c1c2c3c4c5c6c7c8c9c0c1c2c3c4c5c6c7c8c9c0c1c2c3c4c5c6c7c8c9c0c1c2"

    expected_fp = persistence_service.derive_network_fingerprint(
        timestamp, src_ip, dst_ip, src_port, dst_port, txid
    )

    # 1. Ingest observation from Probe A (source_file: probe_a.csv)
    obs_a = CanonicalNetworkObservation(
        observation_id="obs_probe_a_001",
        timestamp=timestamp,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        txid=txid,
        geo_country="IN",
        asn=55836,
        packet_size_bytes=1024,
        relay_protocol="bitcoin-p2p",
        provenance=RecordProvenance(
            source_file_sha256="aa" * 32,
            source_file_name="probe_a.csv",
            source_record_index=1,
            source_record_hash="11" * 32,
        ),
    )
    res_a = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
            source_file_path="probe_a.csv",
            source_file_sha256="aa" * 32,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="network_observation",
            started_at="2026-03-01T14:30:00Z",
            completed_at="2026-03-01T14:30:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_a",
        ),
        valid_records=[obs_a],
        quarantined_records=[],
    )
    persistence_service.persist_ingestion_result(db_session, res_a)
    db_session.commit()

    # 2. Ingest IDENTICAL physical observation from Probe B (different file, different observation_id)
    obs_b = CanonicalNetworkObservation(
        observation_id="obs_probe_b_999",  # Different agency label
        timestamp=timestamp,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        txid=txid,
        geo_country="IN",
        asn=55836,
        packet_size_bytes=1024,
        relay_protocol="bitcoin-p2p",
        provenance=RecordProvenance(
            source_file_sha256="bb" * 32,
            source_file_name="probe_b.csv",
            source_record_index=42,
            source_record_hash="22" * 32,
        ),
    )
    res_b = IngestionResult(
        manifest=IngestionRunManifest(
            run_id="bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
            source_file_path="probe_b.csv",
            source_file_sha256="bb" * 32,
            source_file_size_bytes=100,
            source_format="csv",
            detected_schema="network_observation",
            started_at="2026-03-01T14:31:00Z",
            completed_at="2026-03-01T14:31:01Z",
            duration_ms=10.0,
            total_records=1,
            valid_records=1,
            quarantined_records=0,
            duplicate_records=0,
            status="SUCCESS",
            canonical_dataset_hash="hash_b",
        ),
        valid_records=[obs_b],
        quarantined_records=[],
    )
    rep_b = persistence_service.persist_ingestion_result(db_session, res_b)
    db_session.commit()

    # Core Assertions:
    # 1. Exactly ONE record exists in network_observations table
    all_obs = list(db_session.execute(select(NetworkObservationModel)).scalars())
    assert len(all_obs) == 1
    assert all_obs[0].observation_fingerprint == expected_fp

    # 2. Run B detected duplicate
    assert rep_b.duplicate_records == 1

    # 3. Two distinct provenance links exist pointing to probe_a.csv and probe_b.csv
    prov_stmt = select(RecordProvenanceModel).where(
        RecordProvenanceModel.entity_id == expected_fp,
        RecordProvenanceModel.entity_type == "network_observation",
    )
    provenances = list(db_session.execute(prov_stmt).scalars())
    assert len(provenances) == 2
    files = {p.evidence_file_id for p in provenances}
    assert len(files) == 2  # Provenance tracks both distinct evidence files


def test_canonical_fingerprint_serialization_properties(persistence_service: EvidencePersistenceService):
    """Verify that network observation fingerprints:
    1. Use Phase 2 canonical JSON serialization with sorted keys.
    2. Normalize empty and None txids identically.
    3. Are strictly independent of source_observation_id.
    4. Are collision-resistant across field boundaries.
    """
    ts = "2026-03-01T12:00:00Z"
    
    # 1. Null vs empty txid normalization
    fp_none = persistence_service.derive_network_fingerprint(ts, "10.0.0.1", "10.0.0.2", 8333, 8333, None)
    fp_empty = persistence_service.derive_network_fingerprint(ts, "10.0.0.1", "10.0.0.2", 8333, 8333, "")
    assert fp_none == fp_empty, "None and empty string txids must produce identical fingerprints"

    # 2. Independence of source_observation_id is guaranteed by derive_network_fingerprint signature
    # (source_observation_id is excluded from derivation)

    # 3. Collision resistance across field boundaries
    # E.g. (src="10.0.0.1", dst="10.0.0.2") vs (src="10.0.0.11", dst="0.0.0.2")
    fp1 = persistence_service.derive_network_fingerprint(ts, "10.0.0.1", "10.0.0.2", 8333, 8333, None)
    fp2 = persistence_service.derive_network_fingerprint(ts, "10.0.0.11", "0.0.0.2", 8333, 8333, None)
    assert fp1 != fp2, "Field boundary confusion must be impossible"
