"""Controlled vocabulary, semantics, and key derivation for Phase 4 Cross-Layer Correlation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Strict Invariants & Scientific Disclaimers:
1. Evidence Linkage, NOT Attribution: Correlation establishes deterministic relational
   proximity and co-occurrence in observed data. It NEVER asserts or implies guilt,
   individual identity, or wallet ownership.
2. SPENT_FROM_INPUT_ADDRESS and RECEIVED_TO_OUTPUT_ADDRESS are evidence-backed
   transaction/address UTXO links. They MUST NOT imply:
   - address ownership
   - person identity
   - IP ownership
   - sender identity
   - recipient identity
3. NETWORK_TO_ADDRESS_DERIVED preserves the intermediate transaction TXID.
   The engine NEVER collapses this into an unexplained direct IP -> address relationship.
4. Network <-> Unified matching uses 100% exact canonical field equality on 6 fields:
   txid, src_ip, dst_ip, src_port, dst_port, timestamp.
"""

from enum import Enum
import hashlib
from typing import Optional


class CorrelationType(str, Enum):
    """Supported correlation types across evidence layers."""

    NETWORK_TO_TRANSACTION = "NETWORK_TO_TRANSACTION"
    UNIFIED_TO_TRANSACTION = "UNIFIED_TO_TRANSACTION"
    TRANSACTION_INPUT_ADDRESS = "TRANSACTION_INPUT_ADDRESS"
    TRANSACTION_OUTPUT_ADDRESS = "TRANSACTION_OUTPUT_ADDRESS"
    NETWORK_TO_ADDRESS_DERIVED = "NETWORK_TO_ADDRESS_DERIVED"
    NETWORK_UNIFIED_MATCH = "NETWORK_UNIFIED_MATCH"


class EvidenceClass(str, Enum):
    """Forensic partition between direct observed co-occurrence and derived inferences."""

    OBSERVED = "OBSERVED"
    DERIVED = "DERIVED"


class RelationshipSemantics(str, Enum):
    """Explicit, non-attributive relationship semantics."""

    OBSERVED_ASSOCIATED_WITH_TX = "OBSERVED_ASSOCIATED_WITH_TX"
    SPENT_FROM_INPUT_ADDRESS = "SPENT_FROM_INPUT_ADDRESS"
    RECEIVED_TO_OUTPUT_ADDRESS = "RECEIVED_TO_OUTPUT_ADDRESS"
    DERIVED_LINK_VIA_TRANSACTION = "DERIVED_LINK_VIA_TRANSACTION"
    CO_OBSERVED_TELEMETRY_MATCH = "CO_OBSERVED_TELEMETRY_MATCH"


class ProvenanceRole(str, Enum):
    """Role of an evidence provenance record within a correlation."""

    SOURCE_EVIDENCE = "SOURCE_EVIDENCE"
    TARGET_EVIDENCE = "TARGET_EVIDENCE"
    INTERMEDIATE_EVIDENCE = "INTERMEDIATE_EVIDENCE"


class CorrelationRunStatus(str, Enum):
    """Execution lifecycle status of a correlation run."""

    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    PARTIAL_SUCCESS = "PARTIAL_SUCCESS"
    FAILED = "FAILED"


# Controlled semantics mapping
CORRELATION_SEMANTICS_MAP = {
    CorrelationType.NETWORK_TO_TRANSACTION: (
        EvidenceClass.OBSERVED,
        RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX,
    ),
    CorrelationType.UNIFIED_TO_TRANSACTION: (
        EvidenceClass.OBSERVED,
        RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX,
    ),
    CorrelationType.TRANSACTION_INPUT_ADDRESS: (
        EvidenceClass.OBSERVED,
        RelationshipSemantics.SPENT_FROM_INPUT_ADDRESS,
    ),
    CorrelationType.TRANSACTION_OUTPUT_ADDRESS: (
        EvidenceClass.OBSERVED,
        RelationshipSemantics.RECEIVED_TO_OUTPUT_ADDRESS,
    ),
    CorrelationType.NETWORK_TO_ADDRESS_DERIVED: (
        EvidenceClass.DERIVED,
        RelationshipSemantics.DERIVED_LINK_VIA_TRANSACTION,
    ),
    CorrelationType.NETWORK_UNIFIED_MATCH: (
        EvidenceClass.OBSERVED,
        RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH,
    ),
}


def generate_correlation_key(
    correlation_type: str,
    source_entity_type: str,
    source_entity_id: str,
    target_entity_type: str,
    target_entity_id: str,
    intermediate_entity_id: Optional[str] = None,
) -> str:
    """Deterministic correlation identity using SHA-256; duplicate execution is
    prevented by the deterministic key and database uniqueness constraint, with
    standard cryptographic collision resistance.
    """
    parts = [
        correlation_type.strip(),
        source_entity_type.strip(),
        source_entity_id.strip(),
        target_entity_type.strip(),
        target_entity_id.strip(),
        (intermediate_entity_id or "").strip(),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
