"""Tests for temporal co-occurrence analysis.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 8 Invariants:
- Co-occurrence is explicitly DERIVED.
- Grounded in Phase 4 correlation records.
- Mandatory disclaimer present.
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.cooccurrence import analyze_temporal_cooccurrence, CO_OCCURRENCE_DISCLAIMER
from app.temporal.models import EvidenceClass, TemporalEvent, TemporalEventType, TemporalFindingType


def test_temporal_cooccurrence_grounded():
    """Test co-occurrence grounded in correlation link within window."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    corr_id = str(uuid.uuid4())

    events = [
        TemporalEvent(
            event_id="net:1",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0,
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            observation_fingerprint="fp_1",
            provenance_ids=("prov_net",),
        ),
        TemporalEvent(
            event_id="net:2",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=5.0),
            entity_type="IP",
            entity_id="ip:198.51.100.2",
            observation_fingerprint="fp_2",
            provenance_ids=("prov_uni",),
        ),
    ]

    correlations = [
        {
            "correlation_id": corr_id,
            "source_entity_id": "ip:192.0.2.1",
            "target_entity_id": "ip:198.51.100.2",
            "correlation_type": "NETWORK_UNIFIED_MATCH",
            "provenance_ids": ["prov_corr_1"],
        }
    ]

    run_id = uuid.uuid4()
    findings = analyze_temporal_cooccurrence(
        events=events,
        correlation_records=correlations,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        window_seconds=30.0,
    )

    assert len(findings) == 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.TEMPORAL_CO_OCCURRENCE
    assert f.evidence_class == EvidenceClass.DERIVED
    assert f.elapsed_seconds == 5.0
    assert corr_id in f.supporting_correlation_ids
    assert CO_OCCURRENCE_DISCLAIMER in f.explanation
    assert "Does NOT imply common actor, shared ownership" in f.explanation
