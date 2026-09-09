"""Deterministic signal intensity normalization for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Principles:
1. Deterministic and bounded: All output intensities strictly in [0.0, 1.0].
2. Empirical preservation: Raw value and empirical unit are never overwritten or lost.
3. No batch-dependent normalization: Normalization parameters are fixed in PriorityConfiguration.
"""

import math


def normalize_ml_anomaly(score: float) -> float:
    """Normalize Phase 8 normalized anomaly score [0.0, 100.0] to [0.0, 1.0].

    Method: LINEAR_BOUNDED_PERCENTAGE
    Formula: clamp(score / 100.0, 0.0, 1.0)
    """
    if math.isnan(score) or math.isinf(score):
        return 0.0
    val = score / 100.0
    return max(0.0, min(1.0, float(val)))


def normalize_temporal_burst(burst_count: float, ceiling: float = 20.0) -> float:
    """Normalize temporal burst event count to [0.0, 1.0].

    Method: SATURATED_LINEAR_CEILING
    Formula: clamp(burst_count / ceiling, 0.0, 1.0)
    """
    if math.isnan(burst_count) or math.isinf(burst_count) or burst_count <= 0.0:
        return 0.0
    effective_ceiling = max(1.0, float(ceiling))
    val = burst_count / effective_ceiling
    return max(0.0, min(1.0, float(val)))


def normalize_temporal_velocity(satoshis_per_sec: float) -> float:
    """Normalize value velocity (Satoshis/second) to [0.0, 1.0].

    Method: LOG10_BOUNDED_SCALING
    Formula: clamp(log10(1 + satoshis_per_sec) / log10(1 + 10^8), 0.0, 1.0)
    Reference ceiling is 1 BTC/sec (10^8 satoshis/sec).
    """
    if math.isnan(satoshis_per_sec) or math.isinf(satoshis_per_sec) or satoshis_per_sec <= 0.0:
        return 0.0
    log_val = math.log10(1.0 + float(satoshis_per_sec))
    log_max = math.log10(1.0 + 1e8)
    return max(0.0, min(1.0, float(log_val / log_max)))


def normalize_graph_degree(degree: float, ceiling: float = 50.0) -> float:
    """Normalize graph degree connectivity to [0.0, 1.0].

    Method: LOG_BOUNDED_SCALING
    Formula: clamp(log(1 + degree) / log(1 + ceiling), 0.0, 1.0)
    """
    if math.isnan(degree) or math.isinf(degree) or degree <= 0.0:
        return 0.0
    effective_ceiling = max(1.0, float(ceiling))
    log_val = math.log(1.0 + float(degree))
    log_max = math.log(1.0 + effective_ceiling)
    return max(0.0, min(1.0, float(log_val / log_max)))


def normalize_correlation_density(count: float, ceiling: float = 10.0) -> float:
    """Normalize cross-layer correlation count to [0.0, 1.0].

    Method: SATURATED_LINEAR_CEILING
    Formula: clamp(count / ceiling, 0.0, 1.0)
    """
    if math.isnan(count) or math.isinf(count) or count <= 0.0:
        return 0.0
    effective_ceiling = max(1.0, float(ceiling))
    val = count / effective_ceiling
    return max(0.0, min(1.0, float(val)))


def normalize_behavioral_deviation(deviation: float, ceiling: float = 10.0) -> float:
    """Normalize behavioral robust z-score / metric deviation to [0.0, 1.0].

    Method: SATURATED_Z_CEILING
    Formula: clamp(abs(deviation) / ceiling, 0.0, 1.0)
    """
    if math.isnan(deviation) or math.isinf(deviation):
        return 0.0
    effective_ceiling = max(1.0, float(ceiling))
    val = abs(float(deviation)) / effective_ceiling
    return max(0.0, min(1.0, float(val)))
