"""Tests for Phase 9 math-grounded 7-point explanation generation."""

from app.intelligence.explanation import generate_investigative_explanation
from app.intelligence.fusion import fuse_signals
from app.intelligence.models import EvidenceClass, PriorityConfiguration, SignalSource
from app.intelligence.priority import evaluate_entity_priority
from tests.intelligence.conftest import create_mock_atomic_signal


def test_investigative_explanation_answers_all_seven_forensic_questions():
    """Verify that generated explanation answers all 7 forensic questions with mathematical fidelity."""
    cfg = PriorityConfiguration()
    signals = [
        create_mock_atomic_signal(
            entity_type="IP",
            entity_id="192.168.1.100",
            source_subsystem=SignalSource.ML,
            signal_type="ML_ANOMALY_OUTLIER",
            raw_value=85.0,
            normalized_intensity=0.85,
            provenance_ids=[10, 11],
        ),
        create_mock_atomic_signal(
            entity_type="IP",
            entity_id="192.168.1.100",
            source_subsystem=SignalSource.TEMPORAL,
            signal_type="TEMPORAL_BURST_EVENT",
            raw_value=12.0,
            normalized_intensity=0.60,
            evidence_class=EvidenceClass.DERIVED,
            provenance_ids=[20],
        ),
    ]

    fused = fuse_signals(signals, cfg)[("IP", "192.168.1.100")]
    ev = evaluate_entity_priority(fused, cfg)
    ev.priority_rank = 1  # Assign rank for narrative test

    explanation = generate_investigative_explanation(
        evaluation=ev,
        time_window_start="2026-09-09T10:00:00Z",
        time_window_end="2026-09-09T10:15:00Z",
    )

    # 1. WHY prioritized? Narrative matches score and rank exactly
    assert f"Investigative Priority Score of {ev.priority_score:.2f}" in explanation.narrative_summary
    assert "Rank: 1" in explanation.narrative_summary
    assert ev.priority_band.value in explanation.narrative_summary

    # 2. WHICH signals contributed?
    assert len(explanation.contributing_signals) == 2
    types = {s["signal_type"] for s in explanation.contributing_signals}
    assert "ML_ANOMALY_OUTLIER" in types
    assert "TEMPORAL_BURST_EVENT" in types

    # 3. WHAT evidence supports each signal?
    assert explanation.evidence_summary["supporting_provenance_count"] == 3
    assert set(explanation.evidence_summary["supporting_provenance_ids"]) == {10, 11, 20}

    # 4. WHEN did activity occur?
    time_win = explanation.evidence_summary["time_window"]
    assert time_win["window_start"] == "2026-09-09T10:00:00Z"
    assert time_win["window_end"] == "2026-09-09T10:15:00Z"

    # 5. WHAT is observed vs derived vs inferred?
    tax = explanation.evidence_summary["taxonomy_breakdown"]
    assert tax["INFERRED"] >= 1  # ML
    assert tax["DERIVED"] >= 1   # Temporal

    # 6. WHAT remains uncertain?
    assert "human identity" in explanation.uncertainty_statement
    assert "illicit activity" in explanation.uncertainty_statement

    # 7. WHAT should an investigator inspect next?
    assert len(explanation.recommended_actions) >= 1
    actions_str = " ".join(explanation.recommended_actions)
    assert "baseline" in actions_str or "burst" in actions_str
