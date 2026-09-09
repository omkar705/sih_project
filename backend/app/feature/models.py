"""Domain models, enums, and dataclasses for Phase 7 Behavioral Feature Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Behavioral Representations, NOT Judicial Verdicts: Feature vectors represent
   deterministic empirical and derived measurements. They NEVER determine guilt,
   criminality, legal culpability, person identity, or wallet ownership.
2. MULTI_ENTITY is an analytical finding scope only. It is NEVER a feature entity,
   graph node, person, organization, or cluster.
3. Satoshi values remain exact integers using PostgreSQL BIGINT and Python integer
   arithmetic.
4. Closed Feature Registry: feature_values contains only approved features.
   Unknown keys are strictly rejected.
5. Zero Denominator / Undefined Interval handling: Returns explicit None (JSON null).
   Never silently coerces undefined values to zero.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
import uuid


class FeatureEntityType(str, Enum):
    """Supported entity scopes for Phase 7 behavioral features.

    Strictly restricted to evidence entities. MULTI_ENTITY, PERSON, ORGANIZATION,
    OWNER, CRIMINAL, and CLUSTER are strictly prohibited.
    """
    IP = "IP"
    TRANSACTION = "TRANSACTION"
    ADDRESS = "ADDRESS"


class FeatureValueType(str, Enum):
    """Data types for feature values."""
    INTEGER = "INTEGER"
    FLOAT = "FLOAT"
    BOOLEAN = "BOOLEAN"
    STRING = "STRING"


class FeatureClass(str, Enum):
    """Classification of raw empirical counts vs derived normalized/statistical metrics."""
    RAW = "RAW"
    NORMALIZED = "NORMALIZED"


@dataclass(frozen=True)
class FeatureDefinition:
    """Declarative specification for an approved behavioral feature."""
    name: str
    entity_scope: FeatureEntityType
    feature_class: FeatureClass
    value_type: FeatureValueType
    units: str
    description: str
    formula: str
    source_description: str
    version: str = "1.0.0"
    nullable: bool = False
    allow_zero: bool = True


@dataclass
class BehavioralFeatureRecord:
    """In-memory representation of an evidence-grounded behavioral feature vector."""
    id: uuid.UUID
    feature_run_id: uuid.UUID
    entity_type: str
    entity_id: str
    feature_set_version: str
    activity_count: int
    total_satoshis: int | None
    graph_degree: int
    temporal_burst_count: int
    motif_count: int
    correlation_count: int
    feature_values: dict[str, Any]
    supporting_transaction_ids: list[str] = field(default_factory=list)
    supporting_network_observation_ids: list[str] = field(default_factory=list)
    supporting_unified_observation_ids: list[str] = field(default_factory=list)
    supporting_address_ids: list[str] = field(default_factory=list)
    supporting_correlation_ids: list[str] = field(default_factory=list)
    supporting_temporal_finding_ids: list[str] = field(default_factory=list)
    supporting_provenance_ids: list[int] = field(default_factory=list)
    deterministic_feature_key: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
