"""Tests for Phase 5 edge-to-provenance audit chain verification.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants Enforced:
1. Every graph edge originating from a correlation preserves the correlation_id.
2. Complete provenance retention: Graph edge provenance_ids contains ALL supporting
   record_provenance IDs without truncation.
3. Complete chain: GraphEdge -> EvidenceCorrelation -> CorrelationEvidenceLink -> RecordProvenance.
"""

from datetime import datetime, timezone
import hashlib
import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    RelationshipSemantics,
)
from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    RecordProvenanceModel,
)
from app.graph.builder import EvidenceGraphBuilder
from tests.graph.conftest import (
    seed_address,
    seed_base_file_and_run,
    seed_correlation_run,
    seed_provenance,
    seed_transaction,
)


def test_edge_to_provenance_complete_audit_chain(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that every edge can be traced back to its supporting Phase 4 correlation,
    its correlation_evidence_links, and original record_provenance records.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session, "prov_test.jsonl")
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    txid = "7" * 64
    addr_str = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"

    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1100, timestamp=now_dt)
    addr = seed_address(db_session, address=addr_str, address_type="P2PKH", timestamp=now_dt)
    db_session.flush()

    # Seed 3 distinct provenance records (e.g. multi-file ingestion)
    prov1 = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 1)
    prov2 = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction_output", f"{txid}:0", 2)
    prov3 = seed_provenance(db_session, ev_file.id, ing_run.id, "address", addr_str, 3)

    corr_id = uuid.uuid4()
    corr = EvidenceCorrelationModel(
        correlation_id=corr_id,
        correlation_type=CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="transaction",
        source_entity_id=txid,
        target_entity_type="address",
        target_entity_id=addr_str,
        relationship_semantics=RelationshipSemantics.RECEIVED_TO_OUTPUT_ADDRESS.value,
        correlation_key=hashlib.sha256(b"prov_corr").hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add(corr)
    db_session.flush()

    link1 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=prov1.id, role="SOURCE_EVIDENCE")
    link2 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=prov2.id, role="SOURCE_EVIDENCE")
    link3 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=prov3.id, role="TARGET_EVIDENCE")
    db_session.add_all([link1, link2, link3])
    db_session.commit()

    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    src_node = f"tx:{txid}"
    tgt_node = f"address:{addr_str}"
    edge_data = list(graph.get_edge_data(src_node, tgt_node).values())[0]

    # Verify edge contains correlation_id and all 3 provenance IDs
    assert edge_data["correlation_id"] == str(corr_id)
    assert sorted(edge_data["provenance_ids"]) == sorted([prov1.id, prov2.id, prov3.id])

    # Now verify trace back from edge -> DB
    db_corr = db_session.execute(
        select(EvidenceCorrelationModel).where(EvidenceCorrelationModel.correlation_id == corr_id)
    ).scalar_one()
    assert db_corr is not None

    db_links = db_session.execute(
        select(CorrelationEvidenceLinkModel).where(CorrelationEvidenceLinkModel.correlation_id == corr_id)
    ).scalars().all()
    assert len(db_links) == 3

    linked_prov_ids = {l.record_provenance_id for l in db_links}
    assert linked_prov_ids == {prov1.id, prov2.id, prov3.id}

    db_provs = db_session.execute(
        select(RecordProvenanceModel).where(RecordProvenanceModel.id.in_(linked_prov_ids))
    ).scalars().all()
    assert len(db_provs) == 3
