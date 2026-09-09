"""Tests for repeated temporal relationship detection.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.models import EvidenceClass, TemporalEvent, TemporalEventType, TemporalFindingType
from app.temporal.repeated import detect_repeated_relationships


def test_repeated_relationship_detection():
    """Test detection of recurring relationship across >= 2 transactions."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        # Tx 1: IP and Address
        TemporalEvent(
            event_id="net:1",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0,
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            txid="1111111111111111111111111111111111111111111111111111111111111111",
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="addr:1",
            event_type=TemporalEventType.ADDRESS_ACTIVITY,
            timestamp=t0,
            entity_type="ADDRESS",
            entity_id="address:1TargetAddr",
            txid="1111111111111111111111111111111111111111111111111111111111111111",
            provenance_ids=("prov_1",),
        ),
        # Tx 2: IP and Address
        TemporalEvent(
            event_id="net:2",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=10.0),
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            txid="2222222222222222222222222222222222222222222222222222222222222222",
            provenance_ids=("prov_2",),
        ),
        TemporalEvent(
            event_id="addr:2",
            event_type=TemporalEventType.ADDRESS_ACTIVITY,
            timestamp=t0 + timedelta(seconds=10.0),
            entity_type="ADDRESS",
            entity_id="address:1TargetAddr",
            txid="2222222222222222222222222222222222222222222222222222222222222222",
            provenance_ids=("prov_2",),
        ),
    ]

    run_id = uuid.uuid4()
    findings = detect_repeated_relationships(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        min_repetitions=2,
    )

    assert len(findings) == 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.REPEATED_TEMPORAL_RELATIONSHIP
    assert f.evidence_class == EvidenceClass.DERIVED
    assert f.parameters["repetition_count"] == 2
    assert "Repeated temporal relationship" in f.explanation
