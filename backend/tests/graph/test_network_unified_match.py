"""Dedicated tests for CRITICAL REQUIREMENT 1: NETWORK_UNIFIED_MATCH semantics and observation traceability.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants Enforced:
1. Represent NETWORK_UNIFIED_MATCH as an IP -> IP MultiDiGraph edge ONLY
   while preserving the observation-level evidence that caused the match.
2. Every such edge MUST preserve:
   - network_observation_fingerprint
   - network_observation_id / source_observation_id
   - unified_observation_id
   - supporting correlation_id
   - correlation_type
   - exact_match_context containing:
     txid, src_ip, dst_ip, src_port, dst_port, timestamp
   - evidence_class = OBSERVED
   - provenance identifiers
   - explicit disclaimer:
     "This edge represents an exact co-observation relationship between a
     network observation and a unified observation. It does not imply an
     intrinsic IP-to-IP relationship."
3. Do not collapse distinct observation pairs:
   If N1 + U1 + C1 and N2 + U2 + C2 produce relationships between the same IP endpoints,
   they MUST remain distinct MultiDiGraph edges with deterministic distinct edge identities.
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
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
    UnifiedObservationModel,
)
from app.graph.builder import EvidenceGraphBuilder
from app.graph.models import EdgeRelationshipType
from tests.graph.conftest import (
    seed_base_file_and_run,
    seed_correlation_run,
    seed_network_observation,
    seed_provenance,
    seed_unified_observation,
)


def test_network_unified_match_preserves_observation_level_evidence(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """Verify that a NETWORK_UNIFIED_MATCH edge is an IP -> IP edge that fully preserves
    observation fingerprints, unified observation ID, correlation ID, exact match context,
    and the mandatory disclaimer.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt = datetime.now(timezone.utc)

    src_ip = "192.0.2.55"
    dst_ip = "198.51.100.77"
    txid = "c" * 64
    net_fp = "d" * 64
    uni_id = "uni_obs_999"

    # 1. Seed Network Observation (N1)
    net_obs = seed_network_observation(
        db_session,
        fingerprint=net_fp,
        source_observation_id="net_probe_1",
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=49152,
        txid=txid,
        timestamp=now_dt,
    )

    # 2. Seed Unified Observation (U1)
    uni_obs = seed_unified_observation(
        db_session,
        observation_id=uni_id,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=49152,
        txid=txid,
        timestamp=now_dt,
    )

    # 3. Seed Provenance Records
    prov_net = seed_provenance(db_session, ev_file.id, ing_run.id, "network_observation", net_fp, 1)
    prov_uni = seed_provenance(db_session, ev_file.id, ing_run.id, "unified_observation", uni_id, 2)

    # 4. Seed Phase 4 Correlation (C1)
    corr_id = uuid.uuid4()
    corr = EvidenceCorrelationModel(
        correlation_id=corr_id,
        correlation_type=CorrelationType.NETWORK_UNIFIED_MATCH.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net_fp,
        target_entity_type="unified_observation",
        target_entity_id=uni_id,
        relationship_semantics=RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH.value,
        correlation_key=hashlib.sha256(f"match:{net_fp}:{uni_id}".encode()).hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add(corr)
    db_session.flush()

    # 5. Seed Correlation Evidence Links
    link1 = CorrelationEvidenceLinkModel(
        correlation_id=corr_id,
        record_provenance_id=prov_net.id,
        role="SOURCE_EVIDENCE",
    )
    link2 = CorrelationEvidenceLinkModel(
        correlation_id=corr_id,
        record_provenance_id=prov_uni.id,
        role="TARGET_EVIDENCE",
    )
    db_session.add_all([link1, link2])
    db_session.commit()

    # 6. Build Graph Projection
    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    src_node = f"ip:{src_ip}"
    tgt_node = f"ip:{dst_ip}"

    assert graph.has_node(src_node)
    assert graph.has_node(tgt_node)
    assert graph.has_edge(src_node, tgt_node)

    edges = list(graph.edges(src_node, keys=True, data=True))
    assert len(edges) == 1
    u, v, key, edge_data = edges[0]

    # Assert observation-level evidence preserved
    assert edge_data["relationship_type"] == EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value
    assert edge_data["evidence_class"] == EvidenceClass.OBSERVED.value
    assert edge_data["network_observation_fingerprint"] == net_fp
    assert edge_data["source_observation_id"] == "net_probe_1"
    assert edge_data["unified_observation_id"] == uni_id
    assert edge_data["correlation_id"] == str(corr_id)
    assert edge_data["correlation_type"] == CorrelationType.NETWORK_UNIFIED_MATCH.value

    # Assert exact match context has all 6 canonical fields
    ctx = edge_data["exact_match_context"]
    assert ctx["txid"] == txid
    assert ctx["src_ip"] == src_ip
    assert ctx["dst_ip"] == dst_ip
    assert ctx["src_port"] == 8333
    assert ctx["dst_port"] == 49152
    assert ctx["timestamp"] == now_dt.isoformat()

    # Assert provenance IDs preserved
    assert sorted(edge_data["provenance_ids"]) == sorted([prov_net.id, prov_uni.id])

    # Assert mandatory disclaimer
    expected_disclaimer = (
        "This edge represents an exact co-observation relationship between a "
        "network observation and a unified observation. It does not imply an "
        "intrinsic IP-to-IP relationship."
    )
    assert edge_data["disclaimer"] == expected_disclaimer


def test_distinct_observation_pairs_between_same_ips_remain_distinct_edges(
    clean_db, db_session: Session, graph_builder: EvidenceGraphBuilder
):
    """CRITICAL REGRESSION TEST:
    If N1 + U1 + C1 and N2 + U2 + C2 produce relationships between the same IP endpoints,
    they MUST remain distinct MultiDiGraph edges with deterministic distinct edge identities.
    """
    ev_file, ing_run = seed_base_file_and_run(db_session)
    crun = seed_correlation_run(db_session)
    now_dt1 = datetime(2026, 9, 9, 10, 0, 0, tzinfo=timezone.utc)
    now_dt2 = datetime(2026, 9, 9, 11, 0, 0, tzinfo=timezone.utc)

    src_ip = "192.0.2.100"
    dst_ip = "198.51.100.200"

    # Pair 1: N1 + U1 + C1
    net1_fp = "1" * 64
    uni1_id = "uni_obs_pair_1"
    net1 = seed_network_observation(
        db_session,
        fingerprint=net1_fp,
        source_observation_id="net_p1",
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=50001,
        txid="1" * 64,
        timestamp=now_dt1,
    )
    uni1 = seed_unified_observation(
        db_session,
        observation_id=uni1_id,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=50001,
        txid="1" * 64,
        timestamp=now_dt1,
    )

    # Pair 2: N2 + U2 + C2 (same IP endpoints, different observations & ports/times)
    net2_fp = "2" * 64
    uni2_id = "uni_obs_pair_2"
    net2 = seed_network_observation(
        db_session,
        fingerprint=net2_fp,
        source_observation_id="net_p2",
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=50002,
        txid="2" * 64,
        timestamp=now_dt2,
    )
    uni2 = seed_unified_observation(
        db_session,
        observation_id=uni2_id,
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=8333,
        dst_port=50002,
        txid="2" * 64,
        timestamp=now_dt2,
    )
    db_session.flush()

    # Correlate Pair 1 (C1)
    c1_id = uuid.uuid4()
    c1 = EvidenceCorrelationModel(
        correlation_id=c1_id,
        correlation_type=CorrelationType.NETWORK_UNIFIED_MATCH.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net1_fp,
        target_entity_type="unified_observation",
        target_entity_id=uni1_id,
        relationship_semantics=RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH.value,
        correlation_key=hashlib.sha256(b"pair1").hexdigest(),
        correlation_run_id=crun.id,
    )

    # Correlate Pair 2 (C2)
    c2_id = uuid.uuid4()
    c2 = EvidenceCorrelationModel(
        correlation_id=c2_id,
        correlation_type=CorrelationType.NETWORK_UNIFIED_MATCH.value,
        evidence_class=EvidenceClass.OBSERVED.value,
        source_entity_type="network_observation",
        source_entity_id=net2_fp,
        target_entity_type="unified_observation",
        target_entity_id=uni2_id,
        relationship_semantics=RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH.value,
        correlation_key=hashlib.sha256(b"pair2").hexdigest(),
        correlation_run_id=crun.id,
    )
    db_session.add_all([c1, c2])
    db_session.commit()

    # Build Graph Projection
    projection = graph_builder.build_projection(db_session)
    graph = projection.graph

    src_node = f"ip:{src_ip}"
    tgt_node = f"ip:{dst_ip}"

    # Assert exactly 2 distinct MultiDiGraph edges between src and dst
    assert graph.number_of_edges(src_node, tgt_node) == 2
    edges = list(graph.edges(src_node, keys=True, data=True))
    assert len(edges) == 2

    # Assert distinct edge keys
    edge_keys = [e[2] for e in edges]
    assert len(set(edge_keys)) == 2

    # Assert one edge corresponds to Pair 1 and one corresponds to Pair 2
    fps = {e[3]["network_observation_fingerprint"] for e in edges}
    assert fps == {net1_fp, net2_fp}

    uni_ids = {e[3]["unified_observation_id"] for e in edges}
    assert uni_ids == {uni1_id, uni2_id}

    c_ids = {e[3]["correlation_id"] for e in edges}
    assert c_ids == {str(c1_id), str(c2_id)}
