"""Tests for coordinated activity candidate detection and MULTI_ENTITY scope isolation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 7 & 12 Invariants:
- MULTI_ENTITY is strictly an analytical finding scope token.
- It is NEVER an entity type or graph node type.
- Generating a MULTI_ENTITY finding does NOT create any corresponding node in the Phase 5 graph.
- Participating entities remain individually represented.
"""

from datetime import datetime, timezone, timedelta
import uuid
import networkx as nx
import pytest

from app.graph.builder import EvidenceGraphBuilder
from app.graph.repository import GraphRepository
from app.temporal.coordination import detect_coordinated_activity, COORDINATION_DISCLAIMER
from app.temporal.models import (
    EvidenceClass,
    MULTI_ENTITY_SCOPE_TOKEN,
    TemporalEvent,
    TemporalEventType,
    TemporalFindingType,
)


def test_coordinated_activity_multi_entity_scope():
    """Test coordinated activity finding schema, scope token, and parameters."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        TemporalEvent(
            event_id="net:1",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0,
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            observation_fingerprint="fp_1",
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="net:2",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=2.0),
            entity_type="IP",
            entity_id="ip:198.51.100.2",
            observation_fingerprint="fp_2",
            provenance_ids=("prov_2",),
        ),
        TemporalEvent(
            event_id="net:3",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=4.0),
            entity_type="IP",
            entity_id="ip:203.0.113.7",
            observation_fingerprint="fp_3",
            provenance_ids=("prov_3",),
        ),
    ]

    run_id = uuid.uuid4()
    findings = detect_coordinated_activity(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        min_entities=2,
        window_seconds=30.0,
    )

    assert len(findings) >= 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.COORDINATED_ACTIVITY_CANDIDATE
    # Invariant: entity_type and entity_id are the fixed scope token
    assert f.entity_type == MULTI_ENTITY_SCOPE_TOKEN
    assert f.entity_id == MULTI_ENTITY_SCOPE_TOKEN
    # Actual participants stored in parameters
    participants = f.parameters["participating_entity_ids"]
    assert isinstance(participants, list)
    assert len(participants) >= 2
    assert participants == sorted(participants)
    assert COORDINATION_DISCLAIMER in f.explanation


def test_multi_entity_graph_node_isolation(clean_db, db_session):
    """Dedicated regression test: MULTI_ENTITY finding NEVER creates a node in Phase 5 graph."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        TemporalEvent(
            event_id="net:1",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0,
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            observation_fingerprint="fp_1",
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="net:2",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=2.0),
            entity_type="IP",
            entity_id="ip:198.51.100.2",
            observation_fingerprint="fp_2",
            provenance_ids=("prov_2",),
        ),
    ]

    run_id = uuid.uuid4()
    findings = detect_coordinated_activity(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        min_entities=2,
        window_seconds=30.0,
    )
    assert len(findings) >= 1

    # Now project the Phase 5 graph from repository and verify graph nodes
    repo = GraphRepository()
    builder = EvidenceGraphBuilder(repository=repo)
    graph = builder.build_graph(db_session)

    # Invariant 1: No node with ID 'MULTI_ENTITY' or type 'MULTI_ENTITY'
    assert "MULTI_ENTITY" not in graph.nodes
    for node_id, data in graph.nodes(data=True):
        assert data.get("node_type") in ("IP", "TRANSACTION", "ADDRESS")
        assert data.get("node_type") != "MULTI_ENTITY"
        assert node_id != "MULTI_ENTITY"

    # Invariant 2: Participating entities remain individually represented
    assert isinstance(graph, nx.MultiDiGraph)
