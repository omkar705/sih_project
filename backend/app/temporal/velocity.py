"""Transaction velocity measurement engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Zero-Duration Handling:
   - When delta_t == 0.0 (synchronous events at exact same microsecond):
     - elapsed_seconds = 0.0
     - rate = None
     - is_instantaneous = True
     - ZERO arbitrary epsilon injections.
2. Observed vs Derived:
   - Velocity measurements across time windows are DERIVED analytical measurements.
"""

from dataclasses import dataclass
from datetime import datetime
import uuid

from app.temporal.models import (
    EvidenceClass,
    TemporalEvent,
    TemporalFinding,
    TemporalFindingType,
)
from app.temporal.resolver import (
    canonical_entity_id,
    compute_deterministic_finding_key,
)


@dataclass(frozen=True)
class VelocityMeasurement:
    """Calculated velocity measurement over an event sequence."""
    event_count: int
    elapsed_seconds: float
    rate_events_per_sec: float | None
    is_instantaneous: bool
    window_start: datetime
    window_end: datetime


def calculate_velocity(events: list[TemporalEvent]) -> VelocityMeasurement | None:
    """Calculate velocity over a list of events sorted by timestamp.

    Handles zero-duration safely without division by zero or arbitrary epsilons.
    """
    if not events:
        return None

    sorted_events = sorted(events, key=lambda e: e.timestamp)
    w_start = sorted_events[0].timestamp
    w_end = sorted_events[-1].timestamp
    elapsed = (w_end - w_start).total_seconds()
    count = len(sorted_events)

    if elapsed == 0.0:
        return VelocityMeasurement(
            event_count=count,
            elapsed_seconds=0.0,
            rate_events_per_sec=None,
            is_instantaneous=True,
            window_start=w_start,
            window_end=w_end,
        )
    else:
        rate = count / elapsed
        return VelocityMeasurement(
            event_count=count,
            elapsed_seconds=elapsed,
            rate_events_per_sec=rate,
            is_instantaneous=False,
            window_start=w_start,
            window_end=w_end,
        )


def analyze_transaction_velocity(
    events: list[TemporalEvent],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    velocity_rate_threshold: float = 2.0,
    min_event_count: int = 3,
) -> list[TemporalFinding]:
    """Analyze transaction events and emit TRANSACTION_VELOCITY_SPIKE findings."""
    tx_events = [e for e in events if e.txid]
    if len(tx_events) < min_event_count:
        return []

    # Group by transaction entity or evaluate overall window
    measurement = calculate_velocity(tx_events)
    if not measurement:
        return []

    # Spike condition: rate exceeds threshold OR instantaneous burst meets min_event_count
    is_spike = False
    if measurement.is_instantaneous and measurement.event_count >= min_event_count:
        is_spike = True
    elif measurement.rate_events_per_sec is not None and measurement.rate_events_per_sec >= velocity_rate_threshold:
        is_spike = True

    if not is_spike:
        return []

    supporting_txids = sorted(set(e.txid for e in tx_events if e.txid))
    supporting_prov = sorted(set(p for e in tx_events for p in e.provenance_ids))

    if measurement.is_instantaneous:
        explanation = (
            f"Transaction velocity spike: {measurement.event_count} transactions occurred "
            f"synchronously at timestamp {measurement.window_start.isoformat()} "
            f"(duration 0.000000s; continuous rate undefined)."
        )
    else:
        explanation = (
            f"Transaction velocity spike: {measurement.event_count} transactions occurred over "
            f"{measurement.elapsed_seconds:.6f}s (rate: {measurement.rate_events_per_sec:.2f} tx/s, "
            f"threshold: {velocity_rate_threshold:.2f} tx/s)."
        )

    params = {
        "velocity_rate_threshold": velocity_rate_threshold,
        "min_event_count": min_event_count,
        "is_instantaneous": measurement.is_instantaneous,
        "rate_events_per_sec": measurement.rate_events_per_sec,
    }

    entity_id_val = f"tx:{supporting_txids[0]}" if supporting_txids else "tx:multiple"
    finding_key = compute_deterministic_finding_key(
        analysis_version=analysis_version,
        finding_type=TemporalFindingType.TRANSACTION_VELOCITY_SPIKE.value,
        entity_type="TRANSACTION",
        entity_id=entity_id_val,
        window_start=measurement.window_start,
        window_end=measurement.window_end,
        event_count=measurement.event_count,
        elapsed_seconds=measurement.elapsed_seconds,
        value_satoshis=None,
        supporting_transaction_ids=supporting_txids,
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        parameters=params,
    )

    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=analysis_run_id,
        finding_type=TemporalFindingType.TRANSACTION_VELOCITY_SPIKE,
        entity_type="TRANSACTION",
        entity_id=entity_id_val,
        window_start=measurement.window_start,
        window_end=measurement.window_end,
        event_count=measurement.event_count,
        elapsed_seconds=measurement.elapsed_seconds,
        value_satoshis=None,
        supporting_transaction_ids=supporting_txids,
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=supporting_prov,
        evidence_class=EvidenceClass.DERIVED,
        explanation=explanation,
        parameters=params,
        deterministic_finding_key=finding_key,
    )
    return [finding]
