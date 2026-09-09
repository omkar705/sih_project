"""Dedicated tests for CRITICAL REQUIREMENT 4: OBSERVED vs DERIVED edge semantics.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants Enforced:
1. Observed edges:
   - NETWORK_OBSERVED_TRANSACTION
   - UNIFIED_OBSERVED_TRANSACTION
   - TRANSACTION_INPUT_ADDRESS
   - TRANSACTION_OUTPUT_ADDRESS
   - NETWORK_UNIFIED_MATCH
2. Derived edge:
   - NETWORK_DERIVED_ADDRESS
3. For NETWORK_DERIVED_ADDRESS:
   - evidence_class MUST be DERIVED
   - preserve intermediate_entity_type = transaction
   - preserve intermediate TXID
   - preserve supporting Phase 4 correlation
   - never represent the IP as directly observing the address
"""

from datetime import datetime, timezone
import hashlib
import uuid
import pytest
from sqlalchemy.orm import Session

from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    RelationshipSemantics,
)
from app.db.models import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
)
from app.graph.builder import EvidenceGraphBuilder
from app.graph.models import EdgeRelationshipType
from tests.graph.conftest import (
    seed_address,
    seed_base_file_and_run,
    seed_correlation_run,
    seed_network_observation,
    seed_provenance,
    seed_transaction,
)


def test_network_derived_address_preserves_intermediate_txid(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that NETWORK_DERIVED_ADDRESS has evidence_class='DERIVED', preserves
    intermediate transaction TXID, and never claims the IP directly observed the address.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    src_ip = "192.0.2.77"
    txid = "e" * 64
    addr_str = "bc1qar0srrr7xfkvy5l643lydnw9re59gtzzwf5mdq"
    net_fp = "f" * 64

    # Seed transaction
    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1200, timestamp=now_dt)
    # Seed address
    addr = seed_address(db_session, address=addr_str, address_type="P2WPKH", timestamp=now_dt)
    # Seed network observation
    net_obs = seed_network_observation(
        db_session,
        fingerprint=net_fp,
        source_observation_id="net_probe_der",
        src_ip=src_ip,
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=52345,
        txid=txid,
        timestamp=now_dt,
    )
    db_session.flush()

    # Seed provenance
    p_net = seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", net_fp, 1)
    p_tx = seed_provenance(db_session, ev_file.id, ing_run.id, "transaction", txid, 2)
    p_addr = seed_provenance(db_session, ev_file.id, ing_run.id, "address", addr_str, 3)

    # Seed Phase 4 derived correlation
    corr_id = uuid.uuid4()
    corr = EvidenceCorrelationModel(
        correlation_id=corr_id,
        correlation_type=CorrelationType.NETWORK_TO_ADDRESS_DERIVED.value,
        evidence_class=EvidenceClass.DERIVED.value,
        source_entity_type="network_observation",
        source_entity_id=net_fp,
        target_entity_type="address",
        target_entity_id=addr_str,
        intermediate_entity_type="transaction",
        intermediate_entity_id=txid,
        relationship_semantics=RelationshipSemantics.DERIVED_LINK_VIA_TRANSACTION.value,
        correlation_key=hashlib.sha256(b"der_key").hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add(corr)
    db_session.flush()

    # Link provenance
    l1 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=p_net.id, role="SOURCE_EVIDENCE")
    l2 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=p_tx.id, role="INTERMEDIATE_EVIDENCE")
    l3 = CorrelationEvidenceLinkModel(correlation_id=corr_id, record_provenance_id=p_addr.id, role="TARGET_EVIDENCE")
    db_session.add_all([l1, l2, l3])
    db_session.commit()

    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    src_node = f"ip:{src_ip}"
    tgt_node = f"address:{addr_str}"

    assert graph.has_edge(src_node, tgt_node)
    edge_data = list(graph.get_edge_data(src_node, tgt_node).values())[0]

    # Critical assertions
    assert edge_data["relationship_type"] == EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value
    assert edge_data["evidence_class"] == EvidenceClass.DERIVED.value
    assert edge_data["intermediate_entity_type"] == "transaction"
    assert edge_data["intermediate_entity_id"] == txid
    assert edge_data["intermediate_txid"] == txid
    assert edge_data["correlation_id"] == str(corr_id)
    assert edge_data["network_observation_fingerprint"] == net_fp

    # Provenance linking all 3 stages (source, intermediate, target)
    assert set(edge_data["provenance_ids"]) == {p_net.id, p_tx.id, p_addr.id}

    # Verify disclaimer explicitly denies direct observation
    disclaimer = edge_data["disclaimer"]
    assert "IP does NOT directly observe the address" in disclaimer
    assert "Does NOT imply ownership or identity" in disclaimer


def test_observed_edges_have_evidence_class_observed(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that direct network observations and UTXO spend/receipt edges
    strictly have evidence_class='OBSERVED'.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    src_ip = "192.0.2.88"
    txid = "1" * 64
    addr_str = "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"
    net_fp = "2" * 64

    tx = seed_transaction(db_session, txid=txid, fee_satoshis=1500, timestamp=now_dt)
    addr = seed_address(db_session, address=addr_str, address_type="P2PKH", timestamp=now_dt)
    net_obs = seed_network_observation(
        db_session,
        fingerprint=net_fp,
        source_observation_id="net_p",
        src_ip=src_ip,
        dst_ip="198.51.100.1",
        src_port=8333,
        dst_port=50000,
        txid=txid,
        timestamp=now_dt,
    )
    db_session.flush()

    # 1. NETWORK_TO_TRANSACTION correlation
    c_net_tx = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type=CorrelationType.NETWORK_TO_TRANSACTION.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net_fp,
        target_entity_type="transaction",
        target_entity_id=txid,
        relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX.value,
        correlation_key=hashlib.sha256(b"c_net_tx").hexdigest(),
        correlation_run_id=crun.id,
    )

    # 2. TRANSACTION_INPUT_ADDRESS correlation
    c_in_addr = EvidenceCorrelationModel(
        correlation_id=uuid.uuid4(),
        correlation_type=CorrelationType.TRANSACTION_INPUT_ADDRESS.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="transaction",
        source_entity_id=txid,
        target_entity_type="address",
        target_entity_id=addr_str,
        relationship_semantics=RelationshipSemantics.SPENT_FROM_INPUT_ADDRESS.value,
        correlation_key=hashlib.sha256(b"c_in_addr").hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add_all([c_net_tx, c_in_addr])
    db_session.commit()

    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    # Assert IP -> TX edge is OBSERVED
    edge_net_tx = list(graph.get_edge_data(f"ip:{src_ip}", f"tx:{txid}").values())[0]
    assert edge_net_tx["evidence_class"] == EvidenceClass.OBSERVED.value
    assert edge_net_tx["relationship_type"] == EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value

    # Assert TX -> Address edge is OBSERVED
    edge_in_addr = list(graph.get_edge_data(f"tx:{txid}", f"address:{addr_str}").values())[0]
    assert edge_in_addr["evidence_class"] == EvidenceClass.OBSERVED.value
    assert edge_in_addr["relationship_type"] == EdgeRelationshipType.TRANSACTION_INPUT_ADDRESS.value
