"""Tests for investigative priority scoring, ranking, and bands."""

from app.intelligence.fusion import fuse_signals
from app.intelligence.models import (
    PriorityBand,
    PriorityConfiguration,
    SignalSource,
)
from app.intelligence.priority import (
    assign_priority_band,
    evaluate_entity_priority,
    rank_priority_evaluations,
)
from tests.intelligence.conftest import create_mock_atomic_signal


def test_priority_weights_sum_to_one():
    """Verify that version 1.0.0 priority weights strictly sum to 1.0."""
    cfg = PriorityConfiguration()
    total_weights = (
        cfg.weight_ml
        + cfg.weight_temporal
        + cfg.weight_graph
        + cfg.weight_correlation
        + cfg.weight_behavioral
    )
    assert abs(total_weights - 1.0) < 1e-6


def test_priority_scoring_with_independent_corroboration():
    """Verify base score and corroboration multiplier with independent evidence."""
    cfg = PriorityConfiguration()
    # 3 independent subsystems: ML (0.80), Temporal (0.70), Correlation (0.60)
    signals = [
        create_mock_atomic_signal(
            entity_id="test_entity_1",
            source_subsystem=SignalSource.ML,
            normalized_intensity=0.80,
            provenance_ids=[101],
        ),
        create_mock_atomic_signal(
            entity_id="test_entity_1",
            source_subsystem=SignalSource.TEMPORAL,
            normalized_intensity=0.70,
            provenance_ids=[201],
        ),
        create_mock_atomic_signal(
            entity_id="test_entity_1",
            source_subsystem=SignalSource.CORRELATION,
            normalized_intensity=0.60,
            provenance_ids=[301],
        ),
    ]

    fused_map = fuse_signals(signals, cfg)
    fused = fused_map[("IP", "test_entity_1")]

    ev = evaluate_entity_priority(fused, cfg)

    # Base score: 100 * (0.30*0.80 + 0.25*0.70 + 0.20*0.60) = 100 * (0.24 + 0.175 + 0.12) = 53.5
    # Corroborating subsystems = 3 -> multiplier = 1.0 + 0.10*(3-1) = 1.20
    # Expected final = min(100.0, round(53.5 * 1.20, 2)) = 64.20
    assert ev.priority_score == 64.20
    assert ev.priority_band == PriorityBand.HIGH


def test_priority_scoring_anti_double_counting_multiplier():
    """Verify that when 3 subsystems share ONE underlying observation,

    the corroboration multiplier remains 1.0 (no multi-subsystem bonus).
    """
    cfg = PriorityConfiguration()
    signals = [
        create_mock_atomic_signal(
            entity_id="dependent_entity",
            source_subsystem=SignalSource.ML,
            normalized_intensity=0.80,
            provenance_ids=[1],
        ),
        create_mock_atomic_signal(
            entity_id="dependent_entity",
            source_subsystem=SignalSource.TEMPORAL,
            normalized_intensity=0.70,
            provenance_ids=[1],  # Same observation!
        ),
        create_mock_atomic_signal(
            entity_id="dependent_entity",
            source_subsystem=SignalSource.CORRELATION,
            normalized_intensity=0.60,
            provenance_ids=[1],  # Same observation!
        ),
    ]

    fused_map = fuse_signals(signals, cfg)
    fused = fused_map[("IP", "dependent_entity")]

    ev = evaluate_entity_priority(fused, cfg)

    # Base score is 53.5. Multiplier must be 1.0!
    assert ev.priority_score == 53.50
    assert ev.priority_band == PriorityBand.MEDIUM


def test_priority_bands_and_deterministic_ranking():
    """Verify deterministic tie-breaking: priority_score DESC, entity_id ASC."""
    assert assign_priority_band(90.0) == PriorityBand.CRITICAL
    assert assign_priority_band(85.0) == PriorityBand.CRITICAL
    assert assign_priority_band(84.99) == PriorityBand.HIGH
    assert assign_priority_band(60.0) == PriorityBand.HIGH
    assert assign_priority_band(59.99) == PriorityBand.MEDIUM
    assert assign_priority_band(30.0) == PriorityBand.MEDIUM
    assert assign_priority_band(29.99) == PriorityBand.LOW

    cfg = PriorityConfiguration()
    # Create 3 evaluations with a tie
    s1 = [create_mock_atomic_signal(entity_id="B_entity", normalized_intensity=0.5)]
    s2 = [create_mock_atomic_signal(entity_id="A_entity", normalized_intensity=0.5)]
    s3 = [create_mock_atomic_signal(entity_id="C_entity", normalized_intensity=0.9)]

    f1 = fuse_signals(s1, cfg)[("IP", "B_entity")]
    f2 = fuse_signals(s2, cfg)[("IP", "A_entity")]
    f3 = fuse_signals(s3, cfg)[("IP", "C_entity")]

    ev1 = evaluate_entity_priority(f1, cfg)
    ev2 = evaluate_entity_priority(f2, cfg)
    ev3 = evaluate_entity_priority(f3, cfg)

    ranked = rank_priority_evaluations([ev1, ev2, ev3])

    # Rank 1: C_entity (highest score)
    assert ranked[0].entity_id == "C_entity"
    assert ranked[0].priority_rank == 1

    # Rank 2: A_entity (tied score with B_entity, but A < B lexicographically)
    assert ranked[1].entity_id == "A_entity"
    assert ranked[1].priority_rank == 2

    # Rank 3: B_entity
    assert ranked[2].entity_id == "B_entity"
    assert ranked[2].priority_rank == 3
