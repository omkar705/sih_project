"""Tests for time window boundary behavior and inclusive time filtering.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Correction 5 & 12 Invariants:
- Inclusive boundary: |t_A - t_B| <= W is True.
- Exactly W is INCLUDED.
- W + 1 microsecond is EXCLUDED.
"""

from datetime import datetime, timezone, timedelta
import pytest

from app.temporal.windows import (
    TimeWindow,
    generate_sliding_windows,
    is_within_window,
)


def test_window_exact_boundary_inclusive():
    """Test that delta_t == W is strictly included."""
    t1 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t2 = t1 + timedelta(seconds=30.0)
    assert is_within_window(t1, t2, window_seconds=30.0) is True
    assert is_within_window(t2, t1, window_seconds=30.0) is True


def test_window_exact_boundary_microsecond_exclusion():
    """Test that delta_t == W + 1 microsecond is strictly excluded."""
    t1 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t2 = t1 + timedelta(seconds=30, microseconds=1)
    assert is_within_window(t1, t2, window_seconds=30.0) is False
    assert is_within_window(t2, t1, window_seconds=30.0) is False


def test_window_within_span():
    """Test standard span within window."""
    t1 = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    t2 = t1 + timedelta(seconds=15.5)
    assert is_within_window(t1, t2, window_seconds=30.0) is True


def test_sliding_window_generation():
    """Test sliding window generation count and intervals."""
    start = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 9, 9, 12, 1, 0, tzinfo=timezone.utc)  # 60s
    windows = generate_sliding_windows(start, end, window_seconds=30.0, step_seconds=10.0)
    assert len(windows) == 7
    assert windows[0].duration_seconds == 30.0
    assert windows[0].start == start
    assert windows[0].end == start + timedelta(seconds=30.0)


def test_sliding_window_invalid_args():
    """Test validation on invalid window arguments."""
    start = datetime(2026, 9, 9, 12, 0, 0, tzinfo=timezone.utc)
    end = datetime(2026, 9, 9, 12, 1, 0, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="window_seconds must be > 0"):
        generate_sliding_windows(start, end, window_seconds=0.0, step_seconds=10.0)
    with pytest.raises(ValueError, match="step_seconds must be > 0"):
        generate_sliding_windows(start, end, window_seconds=30.0, step_seconds=-1.0)
