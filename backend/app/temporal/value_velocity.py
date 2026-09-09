"""Value velocity flow engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Exact Satoshi Arithmetic:
   - Uses exact integer Satoshis via PostgreSQL BIGINT and Python integer arithmetic.
   - ZERO floating-point arithmetic for Satoshi value accumulation.
2. Zero-Duration Handling:
   - When delta_t == 0.0 (synchronous events):
     - elapsed_seconds = 0.0
     - value_rate_satoshis_per_sec = None
     - is_instantaneous = True
     - ZERO arbitrary epsilon injections.
3. Observed vs Derived:
   - Value velocity measurements are DERIVED analytical measurements.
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
from app.temporal.resolver import compute_deterministic_finding_key


@dataclass(frozen=True)
class ValueVelocityMeasurement:
    """Exact integer Satoshi value flow velocity measurement."""
    total_satoshis: int                        # Exact Python integer satoshis
    event_count: int
    elapsed_seconds: float
    satoshis_per_sec: float | None             # Continuous rate (None if instantaneous)
    is_instantaneous: bool
    window_start: datetime
    window_end: datetime


def calculate_value_velocity(events: list[TemporalEvent]) -> ValueVelocityMeasurement | None:
    """Calculate exact integer Satoshi velocity over events."""
    val_events = [e for e in events if e.value_satoshis is not None]
    if not val_events:
        return None

    sorted_events = sorted(val_events, key=lambda e: e.timestamp)
    w_start = sorted_events[0].timestamp
    w_end = sorted_events[-1].timestamp
    elapsed = (w_end - w_start).total_seconds()
    count = len(sorted_events)

    # Accumulate strictly using Python integer arithmetic
    total_satoshis: int = 0
    for e in sorted_events:
        if e.value_satoshis is not None:
            total_satoshis += int(e.value_satoshis)

    if elapsed == 0.0:
        return ValueVelocityMeasurement(
            total_satoshis=total_satoshis,
            event_count=count,
            elapsed_seconds=0.0,
            satoshis_per_sec=None,
            is_instantaneous=True,
            window_start=w_start,
            window_end=w_end,
        )
    else:
        rate = float(total_satoshis) / elapsed
        return ValueVelocityMeasurement(
            total_satoshis=total_satoshis,
            event_count=count,
            elapsed_seconds=elapsed,
            satoshis_per_sec=rate,
            is_instantaneous=False,
            window_start=w_start,
            window_end=w_end,
        )


def analyze_value_velocity(
    events: list[TemporalEvent],
    analysis_run_id: uuid.UUID,
    analysis_version: str,
    min_satoshis: int = 100_000_000,  # 1 BTC default threshold
    satoshis_per_sec_threshold: float = 1_000_000.0,
) -> list[TemporalFinding]:
    """Analyze transaction value flow and generate VALUE_VELOCITY_FLOW findings."""
    measurement = calculate_value_velocity(events)
    if not measurement or measurement.total_satoshis < min_satoshis:
        return []

    # Check threshold: instantaneous high value OR continuous rate exceeding threshold
    qualifies = False
    if measurement.is_instantaneous and measurement.total_satoshis >= min_satoshis:
        qualifies = True
    elif measurement.satoshis_per_sec is not None and measurement.satoshis_per_sec >= satoshis_per_sec_threshold:
        qualifies = True

    if not qualifies:
        return []

    supporting_txids = sorted(set(e.txid for e in events if e.txid))
    supporting_prov = sorted(set(p for e in events for p in e.provenance_ids))

    if measurement.is_instantaneous:
        explanation = (
            f"Value velocity flow: {measurement.total_satoshis} satoshis across {measurement.event_count} "
            f"events occurred synchronously at timestamp {measurement.window_start.isoformat()} "
            f"(duration 0.000000s; continuous rate undefined)."
        )
    else:
        explanation = (
            f"Value velocity flow: {measurement.total_satoshis} satoshis across {measurement.event_count} "
            f"events over {measurement.elapsed_seconds:.6f}s "
            f"(rate: {measurement.satoshis_per_sec:.2f} satoshis/s, threshold: {satoshis_per_sec_threshold:.2f})."
        )

    params = {
        "min_satoshis": int(min_satoshis),
        "satoshis_per_sec_threshold": float(satoshis_per_sec_threshold),
        "is_instantaneous": measurement.is_instantaneous,
        "satoshis_per_sec": measurement.satoshis_per_sec,
    }

    entity_id_val = f"tx:{supporting_txids[0]}" if supporting_txids else "tx:aggregate"
    finding_key = compute_deterministic_finding_key(
        analysis_version=analysis_version,
        finding_type=TemporalFindingType.VALUE_VELOCITY_FLOW.value,
        entity_type="TRANSACTION",
        entity_id=entity_id_val,
        window_start=measurement.window_start,
        window_end=measurement.window_end,
        event_count=measurement.event_count,
        elapsed_seconds=measurement.elapsed_seconds,
        value_satoshis=measurement.total_satoshis,
        supporting_transaction_ids=supporting_txids,
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        parameters=params,
    )

    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=analysis_run_id,
        finding_type=TemporalFindingType.VALUE_VELOCITY_FLOW,
        entity_type="TRANSACTION",
        entity_id=entity_id_val,
        window_start=measurement.window_start,
        window_end=measurement.window_end,
        event_count=measurement.event_count,
        elapsed_seconds=measurement.elapsed_seconds,
        value_satoshis=measurement.total_satoshis,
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
