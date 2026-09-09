"""Domain models, enums, and data transfer classes for Phase 6 Temporal Intelligence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Analytical Findings, NOT Judicial Verdicts: Temporal findings are objective forensic
   measurements. They NEVER determine guilt, criminality, legal culpability, person
   identity, or wallet ownership.
2. Temporal Proximity != Causality or Common Ownership: Two events occurring close
   in time does NOT prove common actor identity, joint control, or causal linkage.
3. MULTI_ENTITY is an analytical finding scope only. It is NEVER a graph node,
   an entity type, a person, organization, or cluster.
4. Value calculations use exact integer Satoshis via PostgreSQL BIGINT and Python
   integer arithmetic.
5. Observed timestamps are observed facts; all calculated rates, window summaries,
   bursts, co-occurrences, repeated relationships, motifs, and coordination candidates
   are DERIVED analytical measurements.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
import uuid

# Fixed analytical scope token for multi-entity coordinated activity findings
MULTI_ENTITY_SCOPE_TOKEN = "MULTI_ENTITY"


class TemporalEventType(str, Enum):
    """Categorization of evidence-backed temporal events."""
    TRANSACTION = "transaction"
    NETWORK_OBSERVATION = "network_observation"
    UNIFIED_OBSERVATION = "unified_observation"
    ADDRESS_ACTIVITY = "address_activity"


class TemporalFindingType(str, Enum):
    """Types of temporal analytical findings produced by Phase 6."""
    TRANSACTION_VELOCITY_SPIKE = "TRANSACTION_VELOCITY_SPIKE"
    VALUE_VELOCITY_FLOW = "VALUE_VELOCITY_FLOW"
    ACTIVITY_BURST = "ACTIVITY_BURST"
    TEMPORAL_CO_OCCURRENCE = "TEMPORAL_CO_OCCURRENCE"
    REPEATED_TEMPORAL_RELATIONSHIP = "REPEATED_TEMPORAL_RELATIONSHIP"
    TEMPORAL_MOTIF = "TEMPORAL_MOTIF"
    COORDINATED_ACTIVITY_CANDIDATE = "COORDINATED_ACTIVITY_CANDIDATE"


class TemporalMotifType(str, Enum):
    """Approved schema-grounded temporal motifs.

    Direct TX1 -> TX2 spend motifs are strictly excluded because Phase 3
    transaction_inputs does not persist prevout_hash.
    """
    SYNCHRONOUS_TELEMETRY_MATCH = "SYNCHRONOUS_TELEMETRY_MATCH"
    MULTI_OUTPUT_RAPID_DISPERSAL = "MULTI_OUTPUT_RAPID_DISPERSAL"
    REPEATED_IP_BROADCAST_SEQUENCE = "REPEATED_IP_BROADCAST_SEQUENCE"
    ADDRESS_RECURRENT_ACTIVITY_BURST = "ADDRESS_RECURRENT_ACTIVITY_BURST"


class EvidenceClass(str, Enum):
    """Forensic partition of evidence events versus computed analytical measurements."""
    OBSERVED = "OBSERVED"
    DERIVED = "DERIVED"


@dataclass(frozen=True)
class TemporalEvent:
    """Standardized temporal event derived from persisted Phase 3/4 evidence."""
    event_id: str                              # Collision-free canonical event ID
    event_type: TemporalEventType              # Type of the event
    timestamp: datetime                        # UTC timezone-aware timestamp
    entity_type: str                           # "IP", "TRANSACTION", "ADDRESS"
    entity_id: str                             # Canonical entity ID (e.g. ip:192.0.2.1)
    value_satoshis: int | None = None          # Exact integer Satoshis (or None)
    txid: str | None = None                    # Lowercase 64-char TXID
    observation_fingerprint: str | None = None # Network observation fingerprint
    observation_id: str | None = None          # Unified observation ID
    address: str | None = None                 # Canonical Bitcoin address
    provenance_ids: tuple[str, ...] = ()       # Supporting provenance record IDs
    correlation_ids: tuple[str, ...] = ()      # Supporting Phase 4 correlation IDs
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TemporalFinding:
    """Evidence-grounded analytical finding ready for validation and persistence."""
    id: uuid.UUID
    analysis_run_id: uuid.UUID
    finding_type: TemporalFindingType
    entity_type: str                           # "IP", "TRANSACTION", "ADDRESS", or "MULTI_ENTITY"
    entity_id: str                             # Canonical entity ID or "MULTI_ENTITY" scope token
    window_start: datetime                     # UTC timezone-aware window start
    window_end: datetime                       # UTC timezone-aware window end
    event_count: int                           # Number of events in window
    elapsed_seconds: float                     # Duration in seconds
    value_satoshis: int | None                 # Exact integer Satoshis (or None)
    supporting_transaction_ids: list[str]      # Lowercase 64-char TXIDs
    supporting_network_observation_ids: list[str] # Observation fingerprints
    supporting_unified_observation_ids: list[str] # Unified observation IDs
    supporting_correlation_ids: list[str]      # Correlation UUID strings
    supporting_provenance_ids: list[str]       # Provenance UUID strings
    evidence_class: EvidenceClass              # OBSERVED or DERIVED
    explanation: str                           # Non-accusatory objective explanation
    parameters: dict[str, Any]                 # Canonical parameters that produced this finding
    deterministic_finding_key: str             # SHA-256 canonical finding identity
    created_at: datetime = field(default_factory=datetime.utcnow)
