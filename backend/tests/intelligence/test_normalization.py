"""Tests for deterministic signal normalization and bounding."""

import math
import pytest

from app.intelligence.normalization import (
    normalize_behavioral_deviation,
    normalize_correlation_density,
    normalize_graph_degree,
    normalize_ml_anomaly,
    normalize_temporal_burst,
    normalize_temporal_velocity,
)


def test_normalize_ml_anomaly():
    """Verify ML anomaly score bounded mapping."""
    assert normalize_ml_anomaly(0.0) == 0.0
    assert normalize_ml_anomaly(50.0) == 0.5
    assert normalize_ml_anomaly(100.0) == 1.0
    assert normalize_ml_anomaly(150.0) == 1.0  # Clamped ceiling
    assert normalize_ml_anomaly(-20.0) == 0.0  # Clamped floor
    assert normalize_ml_anomaly(float("nan")) == 0.0
    assert normalize_ml_anomaly(float("inf")) == 0.0


def test_normalize_temporal_burst():
    """Verify temporal burst saturated linear ceiling."""
    assert normalize_temporal_burst(0.0, ceiling=20.0) == 0.0
    assert normalize_temporal_burst(10.0, ceiling=20.0) == 0.5
    assert normalize_temporal_burst(20.0, ceiling=20.0) == 1.0
    assert normalize_temporal_burst(100.0, ceiling=20.0) == 1.0
    assert normalize_temporal_burst(-5.0, ceiling=20.0) == 0.0


def test_normalize_temporal_velocity():
    """Verify log-transformed bounded velocity scaling."""
    assert normalize_temporal_velocity(0.0) == 0.0
    assert 0.0 < normalize_temporal_velocity(1e6) < 1.0
    assert normalize_temporal_velocity(1e8) == 1.0
    assert normalize_temporal_velocity(1e12) == 1.0
    assert normalize_temporal_velocity(-100.0) == 0.0


def test_normalize_graph_degree():
    """Verify log-transformed degree connectivity scaling."""
    assert normalize_graph_degree(0.0, ceiling=50.0) == 0.0
    assert 0.0 < normalize_graph_degree(10.0, ceiling=50.0) < 1.0
    assert normalize_graph_degree(50.0, ceiling=50.0) == 1.0
    assert normalize_graph_degree(500.0, ceiling=50.0) == 1.0


def test_normalize_correlation_and_behavioral():
    """Verify correlation density and behavioral deviation scaling."""
    assert normalize_correlation_density(5.0, ceiling=10.0) == 0.5
    assert normalize_correlation_density(20.0, ceiling=10.0) == 1.0

    assert normalize_behavioral_deviation(5.0, ceiling=10.0) == 0.5
    assert normalize_behavioral_deviation(-5.0, ceiling=10.0) == 0.5  # Absolute value
    assert normalize_behavioral_deviation(15.0, ceiling=10.0) == 1.0
