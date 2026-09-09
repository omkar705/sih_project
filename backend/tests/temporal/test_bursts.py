"""Tests for deterministic activity burst detection.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.bursts import detect_activity_bursts
from app.temporal.models import EvidenceClass, TemporalEvent, TemporalEventType, TemporalFindingType


def test_activity_burst_detection():
    """Test burst detection meeting threshold within window."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = []
    # 5 events for IP 192.0.2.1 within 10 seconds (burst_threshold=5, window=30s)
    for i in range(5):
        events.append(
            TemporalEvent(
                event_id=f"net:{i}",
                event_type=TemporalEventType.NETWORK_OBSERVATION,
                timestamp=t0 + timedelta(seconds=i * 2.0),
                entity_type="IP",
                entity_id="ip:192.0.2.1",
                observation_fingerprint=f"fp_{i}",
                provenance_ids=(f"prov_{i}",),
            )
        )

    run_id = uuid.uuid4()
    findings = detect_activity_bursts(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        burst_threshold=5,
        window_seconds=30.0,
    )
    assert len(findings) == 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.ACTIVITY_BURST
    assert f.entity_id == "ip:192.0.2.1"
    assert f.event_count == 5
    assert f.elapsed_seconds == 8.0
    assert f.evidence_class == EvidenceClass.DERIVED
    assert "Activity burst observed: 5 events" in f.explanation
    # Verify non-accusatory language
    assert "suspicious" not in f.explanation.lower()
    assert "illicit" not in f.explanation.lower()


def test_activity_burst_below_threshold():
    """Test that events below threshold do not trigger a burst finding."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = []
    # 4 events for IP 192.0.2.1 (threshold=5)
    for i in range(4):
        events.append(
            TemporalEvent(
                event_id=f"net:{i}",
                event_type=TemporalEventType.NETWORK_OBSERVATION,
                timestamp=t0 + timedelta(seconds=i * 2.0),
                entity_type="IP",
                entity_id="ip:192.0.2.1",
                observation_fingerprint=f"fp_{i}",
                provenance_ids=(f"prov_{i}",),
            )
        )

    run_id = uuid.uuid4()
    findings = detect_activity_bursts(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        burst_threshold=5,
        window_seconds=30.0,
    )
    assert len(findings) == 0
