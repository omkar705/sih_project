"""Temporal distribution utilities for synthetic blockchain and network events.

Enables generation of realistic velocity, bursts, Poisson arrivals, and cross-layer relay offsets.
"""

from datetime import datetime, timedelta
import random
from typing import List, Tuple


class TemporalEngine:
    """Deterministic timestamp generator across configurable time windows."""

    def __init__(self, rng: random.Random, start_time: datetime, window_hours: float):
        self.rng = rng
        self.start_time = start_time
        self.end_time = start_time + timedelta(hours=window_hours)
        self.total_seconds = int(window_hours * 3600)

    def random_timestamp(self) -> datetime:
        """Return a random timestamp uniformly distributed across the generation window."""
        offset_sec = self.rng.randint(0, max(1, self.total_seconds - 60))
        return self.start_time + timedelta(seconds=offset_sec)

    def generate_poisson_timestamps(self, count: int) -> List[datetime]:
        """Generate a series of sorted timestamps simulating Poisson arrival processes."""
        if count <= 0:
            return []
        raw_offsets = sorted([self.rng.randint(0, self.total_seconds) for _ in range(count)])
        return [self.start_time + timedelta(seconds=sec) for sec in raw_offsets]

    def generate_burst_timestamps(self, center_time: datetime, count: int, duration_seconds: int = 90) -> List[datetime]:
        """Generate tightly concentrated timestamps simulating a transaction burst."""
        half_dur = max(5, duration_seconds // 2)
        timestamps = []
        for _ in range(count):
            delta = self.rng.uniform(-half_dur, half_dur)
            ts = center_time + timedelta(seconds=delta)
            # Ensure within overall bounds
            if ts < self.start_time:
                ts = self.start_time
            if ts > self.end_time:
                ts = self.end_time
            timestamps.append(ts)
        return sorted(timestamps)

    def generate_sequential_hops(
        self, start_ts: datetime, hops: int, min_step_sec: int = 15, max_step_sec: int = 45
    ) -> List[datetime]:
        """Generate rapidly sequential timestamps modeling multi-hop pass-through movement."""
        timestamps = [start_ts]
        current = start_ts
        for _ in range(hops - 1):
            step = self.rng.randint(min_step_sec, max_step_sec)
            current = current + timedelta(seconds=step)
            timestamps.append(current)
        return timestamps

    def generate_network_observation_timestamp(self, tx_time: datetime) -> datetime:
        """Simulate P2P relay observation timing relative to transaction confirmation.
        
        Typically network packet is observed 0.5s to 3s BEFORE block confirmation,
        or slightly after relay gossiping.
        """
        offset_ms = self.rng.randint(-2500, 800)
        return tx_time + timedelta(milliseconds=offset_ms)
