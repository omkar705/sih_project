"""Tests for Phase 9 evidence independence and provenance overlap audit."""

from app.intelligence.independence import audit_evidence_independence
from app.intelligence.models import (
    AtomicSignal,
    EvidenceClass,
    SignalSource,
)
from tests.intelligence.conftest import create_mock_atomic_signal


def test_anti_double_counting_single_observation_pipeline():
    """Verify that multiple derived signals originating from ONE Phase 3 observation

    do NOT inflate independent corroboration count.
    Pipeline: Observation (prov_id=1) -> Correlation -> Temporal -> Behavioral -> ML.
    All share provenance [1].
    """
    signals = [
        create_mock_atomic_signal(
            source_subsystem=SignalSource.CORRELATION,
            signal_type="EXACT_CO_OBSERVATION",
            normalized_intensity=0.80,
            provenance_ids=[1],
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.TEMPORAL,
            signal_type="TEMPORAL_BURST_EVENT",
            normalized_intensity=0.75,
            provenance_ids=[1],
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.BEHAVIORAL,
            signal_type="EXTREME_BEHAVIORAL_METRIC",
            normalized_intensity=0.70,
            provenance_ids=[1],
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.ML,
            signal_type="ML_ANOMALY_OUTLIER",
            normalized_intensity=0.85,
            provenance_ids=[1],
        ),
    ]

    subsystem_intensities = {
        "CORRELATION": 0.80,
        "TEMPORAL": 0.75,
        "BEHAVIORAL": 0.70,
        "ML": 0.85,
    }

    audit = audit_evidence_independence(signals, subsystem_intensities, min_corroboration_threshold=0.15)

    assert audit.total_signals_count == 4
    # Genuinely independent Phase 3 source records is exactly 1
    assert audit.independent_evidence_count == 1
    # Active subsystems is 4
    assert audit.active_subsystems_count == 4
    # But corroborating subsystems count MUST be 1!
    assert audit.corroborating_subsystems_count == 1
    # The remaining 3 subsystems must be identified as dependent derivations
    assert len(audit.dependent_subsystems) == 3


def test_genuinely_independent_evidence_sources():
    """Verify that subsystems with distinct Phase 3 provenance records qualify as independent corroborators."""
    signals = [
        create_mock_atomic_signal(
            source_subsystem=SignalSource.ML,
            signal_type="ML_ANOMALY_OUTLIER",
            normalized_intensity=0.85,
            provenance_ids=[101, 102],
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.TEMPORAL,
            signal_type="TEMPORAL_BURST_EVENT",
            normalized_intensity=0.70,
            provenance_ids=[201, 202],  # Distinct source records
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.CORRELATION,
            signal_type="CROSS_LAYER_MATCH",
            normalized_intensity=0.80,
            provenance_ids=[301],  # Distinct source record
        ),
    ]

    subsystem_intensities = {
        "ML": 0.85,
        "TEMPORAL": 0.70,
        "CORRELATION": 0.80,
    }

    audit = audit_evidence_independence(signals, subsystem_intensities, min_corroboration_threshold=0.15)

    assert audit.total_signals_count == 3
    assert audit.independent_evidence_count == 5  # 101, 102, 201, 202, 301
    assert audit.active_subsystems_count == 3
    assert audit.corroborating_subsystems_count == 3
    assert len(audit.dependent_subsystems) == 0


def test_graph_structural_subsystem_without_provenance():
    """Verify that topological graph metrics without direct provenance links are handled cleanly."""
    signals = [
        create_mock_atomic_signal(
            source_subsystem=SignalSource.ML,
            normalized_intensity=0.80,
            provenance_ids=[10],
        ),
        create_mock_atomic_signal(
            source_subsystem=SignalSource.GRAPH,
            signal_type="HIGH_DEGREE_CONNECTIVITY",
            normalized_intensity=0.60,
            provenance_ids=[],  # Structural topology
        ),
    ]

    subsystem_intensities = {
        "ML": 0.80,
        "GRAPH": 0.60,
    }

    audit = audit_evidence_independence(signals, subsystem_intensities, min_corroboration_threshold=0.15)

    assert audit.independent_evidence_count == 1
    assert audit.active_subsystems_count == 2
    assert audit.corroborating_subsystems_count == 2
