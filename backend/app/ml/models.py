"""Domain models, enums, and dataclasses for Phase 8 AI/ML Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. ANOMALY != CRIME: Model outputs represent statistical deviations from baseline behavior.
   They NEVER determine guilt, criminality, legal culpability, identity attribution,
   wallet ownership, or final investigative priority.
2. Scope Boundaries: Only IP, TRANSACTION, and ADDRESS are valid entity scopes.
   PERSON, ORGANIZATION, OWNER, CRIMINAL, CLUSTER identity, and MULTI_ENTITY are prohibited.
3. Ranking Determinism: Anomaly ranking is strictly ordered by raw_anomaly_score ASC,
   entity_id ASC, independent of clamped normalized scores.
4. Frozen Thresholds: Operational anomaly thresholds are frozen in model metadata during training.
   Inference loads and applies the frozen threshold; it NEVER adapts to batch composition.
5. Post-Hoc Heuristic Explanations: Explanations are explicitly labeled as an analytical
   heuristic and expose values in original empirical units (Satoshis, seconds, counts, ratios).
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
import uuid


class MLModelFamily(str, Enum):
    """Supported ML model families for Phase 8."""
    ISOLATION_FOREST = "ISOLATION_FOREST"
    DBSCAN = "DBSCAN"


class MLEntityScope(str, Enum):
    """Supported canonical entity scopes for Phase 8.

    Strictly limited to evidence entities. MULTI_ENTITY, PERSON, ORGANIZATION,
    OWNER, CRIMINAL, and CLUSTER are strictly prohibited.
    """
    IP = "IP"
    TRANSACTION = "TRANSACTION"
    ADDRESS = "ADDRESS"


class MLRunStatus(str, Enum):
    """Operational lifecycle status of training and inference runs."""
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class AttributionMethod(str, Enum):
    """Method used for feature explainability.

    Explicitly labeled to prevent representing heuristic approximations as ground truth.
    """
    POST_HOC_MARGINAL_DEVIATION_HEURISTIC = "POST_HOC_MARGINAL_DEVIATION_HEURISTIC"


@dataclass(frozen=True)
class FeatureAttribution:
    """Individual feature contribution under the post-hoc heuristic.

    All feature values, baselines, and deviations are in original empirical units.
    """
    feature_name: str
    feature_value: Any
    baseline_median: float
    baseline_iqr: float
    deviation_metric: float
    heuristic_influence_score: float
    units: str
    description: str


@dataclass
class MLExplanation:
    """Post-hoc explanation container for an anomalous entity."""
    id: uuid.UUID
    anomaly_result_id: uuid.UUID
    entity_type: str
    entity_id: str
    attribution_method: str
    top_contributing_features: list[dict[str, Any]]
    explanation_text: str
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MLAnomalyResult:
    """In-memory representation of an analytical anomaly scoring result."""
    id: uuid.UUID
    inference_run_id: uuid.UUID
    feature_record_id: uuid.UUID
    entity_type: str
    entity_id: str
    raw_anomaly_score: float
    normalized_anomaly_score: float
    anomaly_rank: int
    is_anomaly: bool
    threshold_used: float
    model_version: str
    feature_set_version: str
    supporting_provenance_ids: list[int]
    deterministic_result_key: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    explanation: MLExplanation | None = None
