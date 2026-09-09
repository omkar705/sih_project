"""Tests for exact integer Satoshi value flow velocity and zero-duration handling.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Minor Terminology & Exact Satoshi Invariants:
- Exact integer Satoshis using PostgreSQL BIGINT and Python integer arithmetic.
- ZERO floating-point arithmetic for Satoshi value accumulation.
- Zero-duration handling: delta_t == 0.0 -> elapsed_seconds = 0.0, rate = None, is_instantaneous = True.
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.models import TemporalEvent, TemporalEventType, TemporalFindingType
from app.temporal.value_velocity import calculate_value_velocity, analyze_value_velocity


def test_exact_integer_satoshi_accumulation():
    """Verify that satoshis are accumulated strictly using exact Python integer arithmetic."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    sats_1 = 21_000_000_000_000_00  # 21M BTC in Satoshis (large 64-bit integer)
    sats_2 = 1

    events = [
        TemporalEvent(
            event_id="tx:1",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t0,
            entity_type="TRANSACTION",
            entity_id="tx:1",
            value_satoshis=sats_1,
            txid="1111111111111111111111111111111111111111111111111111111111111111",
        ),
        TemporalEvent(
            event_id="tx:2",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t0 + timedelta(seconds=10.0),
            entity_type="TRANSACTION",
            entity_id="tx:2",
            value_satoshis=sats_2,
            txid="2222222222222222222222222222222222222222222222222222222222222222",
        ),
    ]

    meas = calculate_value_velocity(events)
    assert meas is not None
    assert isinstance(meas.total_satoshis, int)
    # If floating-point arithmetic were used, 21_000_000_000_000_00 + 1 would lose precision in IEEE 754 float
    assert meas.total_satoshis == sats_1 + sats_2
    assert meas.elapsed_seconds == 10.0
    assert meas.is_instantaneous is False


def test_value_velocity_zero_duration():
    """Verify zero-duration value velocity flow rate handling."""
    t_sync = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    events = [
        TemporalEvent(
            event_id="tx:1",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t_sync,
            entity_type="TRANSACTION",
            entity_id="tx:1",
            value_satoshis=150_000_000,
            txid="1111111111111111111111111111111111111111111111111111111111111111",
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="tx:2",
            event_type=TemporalEventType.TRANSACTION,
            timestamp=t_sync,
            entity_type="TRANSACTION",
            entity_id="tx:2",
            value_satoshis=250_000_000,
            txid="2222222222222222222222222222222222222222222222222222222222222222",
            provenance_ids=("prov_2",),
        ),
    ]

    meas = calculate_value_velocity(events)
    assert meas is not None
    assert meas.total_satoshis == 400_000_000
    assert meas.elapsed_seconds == 0.0
    assert meas.satoshis_per_sec is None
    assert meas.is_instantaneous is True

    run_id = uuid.uuid4()
    findings = analyze_value_velocity(
        events=events,
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        min_satoshis=100_000_000,
    )
    assert len(findings) == 1
    f = findings[0]
    assert f.finding_type == TemporalFindingType.VALUE_VELOCITY_FLOW
    assert f.value_satoshis == 400_000_000
    assert f.elapsed_seconds == 0.0
    assert f.parameters["is_instantaneous"] is True
    assert f.parameters["satoshis_per_sec"] is None
    assert "continuous rate undefined" in f.explanation
