"""Configurable time window engine for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Exact Inclusive Window Boundary:
   - |t_A - t_B| <= W is strictly inclusive.
   - delta_t == W is included.
   - delta_t == W + 1 microsecond is excluded.
2. Chronological Ordering:
   - All events are evaluated in strict UTC chronological order.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass(frozen=True)
class TimeWindow:
    """Defined temporal window interval [start, end]."""
    start: datetime
    end: datetime

    @property
    def duration_seconds(self) -> float:
        return (self.end - self.start).total_seconds()


def is_within_window(t1: datetime, t2: datetime, window_seconds: float) -> bool:
    """Check if two timestamps are within window_seconds of each other.

    Boundary rule: |t1 - t2| <= window_seconds (inclusive).
    """
    diff = abs((t1 - t2).total_seconds())
    return diff <= float(window_seconds)


def filter_events_in_window(
    events: list,
    start: datetime,
    end: datetime,
) -> list:
    """Filter events within inclusive window bounds [start, end]."""
    return [e for e in events if start <= e.timestamp <= end]


def generate_sliding_windows(
    start_time: datetime,
    end_time: datetime,
    window_seconds: float,
    step_seconds: float,
) -> list[TimeWindow]:
    """Generate sliding windows of size window_seconds stepping by step_seconds."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be > 0")
    if step_seconds <= 0:
        raise ValueError("step_seconds must be > 0")
    if start_time > end_time:
        return []

    windows = []
    current_start = start_time
    w_delta = timedelta(seconds=window_seconds)
    s_delta = timedelta(seconds=step_seconds)

    while current_start <= end_time:
        current_end = current_start + w_delta
        windows.append(TimeWindow(start=current_start, end=current_end))
        current_start += s_delta

    return windows
