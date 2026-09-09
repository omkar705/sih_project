"""Tests verifying complete multi-run and multi-file provenance retention.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Requirement 1 & 10:
"Do not assume that a source/target entity has exactly one provenance record.
For every persisted evidence correlation:
- identify ALL authoritative provenance records supporting the source entity
- identify ALL authoritative provenance records supporting the target entity
- create the corresponding correlation provenance links without arbitrarily
  selecting a single source record.
The correlation must answer:
'Which exact evidence records caused this relationship to exist?'"
"""

from datetime import datetime, timezone
import hashlib
import pytest
from sqlalchemy import select

from app.correlation import CorrelationEngineService, CorrelationRunRequest, CorrelationType
from app.db.models import (
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
)
from tests.correlation.conftest import seed_provenance, seed_run_and_file


def test_correlation_retains_all_multi_run_provenance_links(clean_db, db_session, correlation_service):
    """When an entity originates across multiple ingestion runs/files, correlation retains ALL provenance records."""
    # 1. Seed Run 1 from File 1 (mempool ingestion)
    file1, run1 = seed_run_and_file(db_session, "mempool_dump_run1.jsonl")
    txid = hashlib.sha256(b"multi_run_tx_test").hexdigest()
    now_dt = datetime.now(timezone.utc)

    tx = BlockchainTransactionModel(
        txid=txid,
        canonical_content_hash="aa" * 32,
        block_timestamp=now_dt,
        fee_satoshis=2000,
        fee_btc=0.00002,
        total_input_satoshis=100000,
        total_input_btc=0.001,
        total_output_satoshis=98000,
        total_output_btc=0.00098,
        input_count=1,
        output_count=1,
        dominant_script_type="p2wpkh",
    )
    db_session.add(tx)
    # Provenance record from Run 1
    tx_prov_run1 = seed_provenance(db_session, file1.id, run1.id, "transaction", txid, 1)

    # 2. Seed Run 2 from File 2 (block confirmation re-ingestion of same transaction)
    file2, run2 = seed_run_and_file(db_session, "block_confirmation_run2.jsonl")
    # Provenance record from Run 2 for the same transaction entity
    tx_prov_run2 = seed_provenance(db_session, file2.id, run2.id, "transaction", txid, 1)

    # 3. Seed Run 3 from File 3 (network observation)
    file3, run3 = seed_run_and_file(db_session, "network_telemetry_run3.jsonl")
    obs_fp = hashlib.sha256(b"multi_prov_net").hexdigest()
    net_obs = NetworkObservationModel(
        observation_fingerprint=obs_fp,
        source_observation_id="net_multi_001",
        observation_timestamp=now_dt,
        src_ip="192.0.2.77",
        dst_ip="198.51.100.99",
        src_port=8333,
        dst_port=8333,
        txid=txid,
        geo_country="IN",
        asn=13335,
        packet_size_bytes=240,
        relay_protocol="bitcoin_p2p",
        canonical_content_hash="bb" * 32,
    )
    db_session.add(net_obs)
    db_session.flush()
    net_prov_run3 = seed_provenance(db_session, file3.id, run3.id, "network_observation", obs_fp, 1)

    # 4. Execute correlation for Rule A (NETWORK_TO_TRANSACTION)
    req = CorrelationRunRequest(correlation_types=[CorrelationType.NETWORK_TO_TRANSACTION])
    summary = correlation_service.run_correlation(db_session, req)

    assert summary.status == "SUCCESS"
    assert summary.correlations_created == 1

    # 5. Fetch correlation and all evidence links
    corr = db_session.execute(
        select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_type == CorrelationType.NETWORK_TO_TRANSACTION.value
        )
    ).scalar_one()

    links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(
            CorrelationEvidenceLinkModel.correlation_id == corr.correlation_id
        )
    ).scalars().all()

    # CRITICAL ASSERTIONS:
    # We must have 3 links total: 1 for network observation, and BOTH provenance records for the transaction!
    assert len(links) == 3, f"Expected 3 provenance links, found {len(links)}"

    source_links = [l for l in links if l.role == "SOURCE_EVIDENCE"]
    target_links = [l for l in links if l.role == "TARGET_EVIDENCE"]

    assert len(source_links) == 1
    assert source_links[0].record_provenance_id == net_prov_run3.id

    # The transaction has provenance from Run 1 AND Run 2 — BOTH must be linked!
    assert len(target_links) == 2
    target_prov_ids = {l.record_provenance_id for l in target_links}
    assert tx_prov_run1.id in target_prov_ids, "Provenance from Run 1 was lost!"
    assert tx_prov_run2.id in target_prov_ids, "Provenance from Run 2 was lost!"
