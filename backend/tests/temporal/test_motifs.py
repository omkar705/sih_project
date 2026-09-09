"""Tests for schema-grounded temporal motifs.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 6 & 12 Invariants:
- Grounded strictly in existing Phase 3/4 relationships.
- Unsupported motifs (RAPID_RELAY_TO_SPEND) are REJECTED and never generated.
"""

from datetime import datetime, timezone, timedelta
import uuid
import pytest

from app.temporal.models import (
    EvidenceClass,
    TemporalEvent,
    TemporalEventType,
    TemporalFinding,
    TemporalFindingType,
    TemporalMotifType,
)
from app.temporal.motifs import detect_schema_grounded_motifs
from app.temporal.validation import validate_temporal_finding, TemporalValidationError


def test_schema_grounded_motifs_generated():
    """Test generation of approved schema-grounded motifs."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    txid1 = "1111111111111111111111111111111111111111111111111111111111111111"
    txid2 = "2222222222222222222222222222222222222222222222222222222222222222"

    events = [
        # Repeated IP broadcast sequence
        TemporalEvent(
            event_id="net:1",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0,
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            observation_fingerprint="fp_1",
            txid=txid1,
            provenance_ids=("prov_1",),
        ),
        TemporalEvent(
            event_id="net:2",
            event_type=TemporalEventType.NETWORK_OBSERVATION,
            timestamp=t0 + timedelta(seconds=5.0),
            entity_type="IP",
            entity_id="ip:192.0.2.1",
            observation_fingerprint="fp_2",
            txid=txid2,
            provenance_ids=("prov_2",),
        ),
    ]

    run_id = uuid.uuid4()
    findings = detect_schema_grounded_motifs(
        events=events,
        correlation_records=[],
        analysis_run_id=run_id,
        analysis_version="1.0.0",
        window_seconds=30.0,
    )

    assert len(findings) >= 1
    motif_types = [f.parameters.get("motif_type") for f in findings]
    assert TemporalMotifType.REPEATED_IP_BROADCAST_SEQUENCE.value in motif_types


def test_unsupported_motif_rejected_by_validator():
    """Verify that ungrounded spend-chain motifs (RAPID_RELAY_TO_SPEND) fail validation."""
    t0 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    run_id = uuid.uuid4()

    params = {
        "motif_type": "RAPID_RELAY_TO_SPEND",
        "window_seconds": 30.0,
    }

    finding = TemporalFinding(
        id=uuid.uuid4(),
        analysis_run_id=run_id,
        finding_type=TemporalFindingType.TEMPORAL_MOTIF,
        entity_type="TRANSACTION",
        entity_id="tx:test",
        window_start=t0,
        window_end=t0 + timedelta(seconds=5),
        event_count=2,
        elapsed_seconds=5.0,
        value_satoshis=None,
        supporting_transaction_ids=["tx1", "tx2"],
        supporting_network_observation_ids=[],
        supporting_unified_observation_ids=[],
        supporting_correlation_ids=[],
        supporting_provenance_ids=["prov_1"],
        evidence_class=EvidenceClass.DERIVED,
        explanation="Fabricated spend chain motif",
        parameters=params,
        deterministic_finding_key="a" * 64,
    )

    with pytest.raises(TemporalValidationError, match="Unsupported motif 'RAPID_RELAY_TO_SPEND' rejected"):
        validate_temporal_finding(finding, "1.0.0")
