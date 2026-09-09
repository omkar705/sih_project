"""Tests for analytical confidence and qualitative uncertainty."""

from app.intelligence.models import (
    ConfidenceBand,
    IndependenceAuditResult,
    SignalSource,
)
from app.intelligence.uncertainty import compute_analytical_confidence
from tests.intelligence.conftest import create_mock_atomic_signal


def test_confidence_multi_subsystem_agreement_and_completeness():
    """Verify high confidence when subsystems agree and multi-layer evidence is present."""
    audit = IndependenceAuditResult(
        total_signals_count=3,
        independent_evidence_count=3,
        active_subsystems_count=3,
        corroborating_subsystems_count=3,
        subsystem_provenance_map={},
        dependent_subsystems=[],
        all_provenance_ids=[1, 2, 3],
    )

    # Signals with both network (CORRELATION) and blockchain (ADDRESS)
    signals = [
        create_mock_atomic_signal(
            entity_type="IP",
            source_subsystem=SignalSource.CORRELATION,
        ),
        create_mock_atomic_signal(
            entity_type="ADDRESS",
            source_subsystem=SignalSource.ML,
        ),
    ]

    score, band, summary = compute_analytical_confidence(
        independence_audit=audit,
        signals=signals,
        has_conflicts_or_quarantine=False,
    )

    # F_agree = 3/5 = 0.60
    # F_complete = 1.0
    # Raw = 0.50*0.60 + 0.50*1.0 = 0.30 + 0.50 = 0.80
    assert score == 0.80
    assert band == ConfidenceBand.HIGH
    assert summary["has_cross_layer_evidence"] is True
    assert summary["has_conflicts_or_quarantine"] is False


def test_confidence_penalty_on_conflicts():
    """Verify 0.20 penalty deduction when entity has recorded conflicts in Phase 3."""
    audit = IndependenceAuditResult(
        total_signals_count=3,
        independent_evidence_count=3,
        active_subsystems_count=3,
        corroborating_subsystems_count=3,
        subsystem_provenance_map={},
        dependent_subsystems=[],
        all_provenance_ids=[1, 2, 3],
    )
    signals = [
        create_mock_atomic_signal(
            entity_type="IP",
            source_subsystem=SignalSource.CORRELATION,
        ),
        create_mock_atomic_signal(
            entity_type="ADDRESS",
            source_subsystem=SignalSource.ML,
        ),
    ]

    score, band, summary = compute_analytical_confidence(
        independence_audit=audit,
        signals=signals,
        has_conflicts_or_quarantine=True,  # Conflict flag!
    )

    # 0.80 - 0.20 = 0.60
    assert score == 0.60
    assert band == ConfidenceBand.MODERATE
    assert summary["has_conflicts_or_quarantine"] is True
    assert any("conflicts" in c for c in summary["qualitative_caveats"])


def test_qualitative_uncertainty_caveats_always_present():
    """Verify standard forensic uncertainty caveats (endpoint!=identity, anomaly!=crime) are present."""
    audit = IndependenceAuditResult(
        total_signals_count=1,
        independent_evidence_count=1,
        active_subsystems_count=1,
        corroborating_subsystems_count=1,
        subsystem_provenance_map={},
        dependent_subsystems=[],
        all_provenance_ids=[1],
    )
    signals = [create_mock_atomic_signal()]

    _, _, summary = compute_analytical_confidence(audit, signals)
    caveats = " ".join(summary["qualitative_caveats"])
    assert "human identity" in caveats
    assert "illicit activity" in caveats
