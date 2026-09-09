"""Tests for Phase 9 multi-signal evidence fusion."""

from app.intelligence.fusion import fuse_signals
from app.intelligence.models import PriorityConfiguration, SignalSource
from tests.intelligence.conftest import create_mock_atomic_signal


def test_fuse_signals_entity_grouping_and_peak_intensity():
    """Verify entity grouping and peak intensity computation within subsystems."""
    cfg = PriorityConfiguration()
    signals = [
        # Entity 1 signals
        create_mock_atomic_signal(
            entity_type="IP",
            entity_id="10.0.0.1",
            source_subsystem=SignalSource.ML,
            normalized_intensity=0.60,
        ),
        create_mock_atomic_signal(
            entity_type="IP",
            entity_id="10.0.0.1",
            source_subsystem=SignalSource.ML,
            normalized_intensity=0.85,  # Peak ML intensity
        ),
        create_mock_atomic_signal(
            entity_type="IP",
            entity_id="10.0.0.1",
            source_subsystem=SignalSource.TEMPORAL,
            normalized_intensity=0.70,
        ),
        # Entity 2 signals
        create_mock_atomic_signal(
            entity_type="ADDRESS",
            entity_id="addr_abc",
            source_subsystem=SignalSource.GRAPH,
            normalized_intensity=0.90,
        ),
    ]

    fused_map = fuse_signals(signals, cfg)

    assert len(fused_map) == 2
    assert ("IP", "10.0.0.1") in fused_map
    assert ("ADDRESS", "addr_abc") in fused_map

    e1 = fused_map[("IP", "10.0.0.1")]
    assert len(e1.signals) == 3
    # Subsystem intensity must equal peak signal intensity
    assert e1.subsystem_intensities["ML"] == 0.85
    assert e1.subsystem_intensities["TEMPORAL"] == 0.70
    assert e1.subsystem_intensities["GRAPH"] == 0.0

    e2 = fused_map[("ADDRESS", "addr_abc")]
    assert len(e2.signals) == 1
    assert e2.subsystem_intensities["GRAPH"] == 0.90
