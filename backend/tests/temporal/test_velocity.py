"""Tests for transaction velocity measurement and zero-duration handling.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 5 & 12 Invariants:
- Zero-duration velocity handling:
  - delta_t == 0.0 -> elapsed_seconds = 0.0, rate = None, is_instantaneous = True
  - ZERO arbitrary epsilon injections.
  - No division by zero.
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.models import TemporalEvent, TemporalEventType, TemporalFindingType
from app.temporal.velocity import calculate_velocity, analyze_transaction_velocity


def test_velocity_calculation_continuous():
    """Test velocity rate calculation over non-zero duration."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        TemporalEvent(
            event_id="tx:1",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t0,
            entity_type="TRANSACTION",
            entity_id="tx:1",
            txid="1111111111111111111111111111111111111111111111111111111111111111",
        ),
        TemporalEvent(
            event_id="tx:2",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t0 + timedelta(seconds=2.0),
            entity_type="TRANSACTION",
            entity_id="tx:2",
            txid="2222222222222222222222222222222222222222222222222222222222222222",
        ),
        TemporalEvent(
            event_id="tx:3",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t0 + timedelta(seconds=4.0),
            entity_type="TRANSACTION",
            entity_id="tx:3",
            txid="3333333333333333333333333333333333333333333333333333333333333333",
        ),
    ]
    meas = calculate_velocity(events)
    assert meas is not None
    assert meas.event_count == 3
    assert meas.elapsed_seconds == 4.0
    assert meas.rate_events_per_sec == 3 / 4.0
    assert meas.is_instantaneous is False


def test_velocity_zero_duration_handling():
    """Test zero-duration handling with synchronous identical timestamps (Correction 5)."""
    t_sync = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        TemporalEvent(
            event_id="tx:1",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t_sync,
            entity_type="TRANSACTION",
            entity_id="tx:1",
            txid="1111111111111111111111111111111111111111111111111111111111111111",
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="tx:2",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t_sync,
            entity_type="TRANSACTION",
            entity_id="tx:2",
            txid="2222222222222222222222222222222222222222222222222222222222222222",
            provenance_ids=("prov_2",),
        ),
        TemporalEvent(
            event_id="tx:3",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t_sync,
            entity_type="TRANSACTION",
            entity_id="tx:3",
            txid="3333333333333333333333333333333333333333333333333333333333333333",
            provenance_ids=("prov_3",),
        ),
    ]

    meas = calculate_velocity(events)
    assert meas is not None
    assert meas.event_count == 3
    assert meas.elapsed_seconds == 0.0
    assert meas.rate_events_per_sec is None
    assert meas.is_instantaneous is True

    # Test finding generation
    run_id = uuid.uuid4()
    findings = analyze_transaction_velocity(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        min_event_count=3,
    )
    assert len(findings) == 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.TRANSACTION_VELOCITY_SPIKE
    assert f.elapsed_seconds == 0.0
    assert f.parameters["is_instantaneous"] is True
    assert f.parameters["rate_events_per_sec"] is None
    assert "synchronously" in f.explanation
    assert "continuous rate undefined" in f.explanation
