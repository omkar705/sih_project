"""Deterministic event identity and finding key resolution for Phase 6.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Canonical Event Identity: Collision-free, namespaced identifiers strictly
   grounded in actual persisted database column values.
2. Deterministic Finding Key: SHA-256 over 14 canonical fields including
   exact supporting evidence IDs, window bounds, parameters, and version.
   Different evidence sets -> different finding key.
3. MULTI_ENTITY Key Resolution: The finding key MUST incorporate the actual
   sorted participant canonical entity IDs, NEVER merely the literal "MULTI_ENTITY" token.
"""

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from app.temporal.models import MULTI_ENTITY_SCOPE_TOKEN, TemporalEventType


def format_canonical_utc(dt: datetime) -> str:
    """Format datetime as strict ISO 8601 UTC string with microseconds.

    Format: YYYY-MM-DDTHH:MM:SS.ffffff+00:00
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.%f+00:00")


def canonical_event_id(
    event_type: TemporalEventType,
    primary_id: str,
    secondary_id: str | None = None,
) -> str:
    """Generate collision-free canonical event identifier.

    Prefixes:
    - transaction:<lowercase_64char_txid>
    - network_observation:<64char_observation_fingerprint>
    - unified_observation:<observation_id>
    - address_activity:<canonical_address>:<lowercase_64char_txid>
    """
    if event_type == TemporalEventType.TRANSACTION:
        return f"transaction:{primary_id.lower().strip()}"
    elif event_type == TemporalEventType.NETWORK_OBSERVATION:
        return f"network_observation:{primary_id.strip()}"
    elif event_type == TemporalEventType.UNIFIED_OBSERVATION:
        return f"unified_observation:{primary_id.strip()}"
    elif event_type == TemporalEventType.ADDRESS_ACTIVITY:
        if not secondary_id:
            raise ValueError("ADDRESS_ACTIVITY event requires secondary_id (txid)")
        return f"address_activity:{primary_id.strip()}:{secondary_id.lower().strip()}"
    else:
        raise ValueError(f"Unknown event type: {event_type}")


def canonical_entity_id(entity_type: str, raw_id: str) -> str:
    """Generate canonical entity identifier for graph node reference."""
    clean_type = entity_type.upper().strip()
    clean_id = raw_id.strip()
    if clean_type == "IP":
        return f"ip:{clean_id}"
    elif clean_type == "TRANSACTION":
        return f"tx:{clean_id.lower()}"
    elif clean_type == "ADDRESS":
        return f"address:{clean_id}"
    elif clean_type == MULTI_ENTITY_SCOPE_TOKEN:
        return MULTI_ENTITY_SCOPE_TOKEN
    return f"{clean_type.lower()}:{clean_id}"


def compute_deterministic_finding_key(
    analysis_version: str,
    finding_type: str,
    entity_type: str,
    entity_id: str,
    window_start: datetime,
    window_end: datetime,
    event_count: int,
    elapsed_seconds: float,
    value_satoshis: int | None,
    supporting_transaction_ids: list[str],
    supporting_network_observation_ids: list[str],
    supporting_unified_observation_ids: list[str],
    supporting_correlation_ids: list[str],
    parameters: dict[str, Any],
) -> str:
    """Compute deterministic finding key using SHA-256 with standard cryptographic collision resistance.

    Formula payload:
    1. analysis_version
    2. finding_type
    3. entity_type
    4. canonical_entity_id:
       - If MULTI_ENTITY: sorted pipe-delimited list of participating entity IDs
       - Else: entity_id
    5. window_start (ISO 8601 UTC)
    6. window_end (ISO 8601 UTC)
    7. event_count
    8. elapsed_seconds (6 decimal places)
    9. value_satoshis (integer string or "NONE")
    10. sorted_transaction_ids (lowercase, comma-separated)
    11. sorted_network_observation_ids (comma-separated)
    12. sorted_unified_observation_ids (comma-separated)
    13. sorted_correlation_ids (comma-separated)
    14. canonical_parameters (compact sorted-keys JSON)
    """
    # 4. Canonical entity resolution (MULTI_ENTITY uses sorted participant IDs)
    if entity_type == MULTI_ENTITY_SCOPE_TOKEN:
        participants = parameters.get("participating_entity_ids", [])
        if not participants:
            raise ValueError("MULTI_ENTITY finding requires non-empty participating_entity_ids in parameters")
        canonical_eid = "|".join(sorted(str(p).strip() for p in participants))
    else:
        canonical_eid = str(entity_id).strip()

    # 5 & 6. Timestamps
    ws_str = format_canonical_utc(window_start)
    we_str = format_canonical_utc(window_end)

    # 7. Event count
    ec_str = str(int(event_count))

    # 8. Elapsed seconds
    es_str = f"{float(elapsed_seconds):.6f}"

    # 9. Value satoshis
    vs_str = str(int(value_satoshis)) if value_satoshis is not None else "NONE"

    # 10. Sorted transaction IDs
    tx_str = ",".join(sorted(set(str(tx).lower().strip() for tx in supporting_transaction_ids if tx)))

    # 11. Sorted network observation IDs
    net_str = ",".join(sorted(set(str(fp).strip() for fp in supporting_network_observation_ids if fp)))

    # 12. Sorted unified observation IDs
    uni_str = ",".join(sorted(set(str(uid).strip() for uid in supporting_unified_observation_ids if uid)))

    # 13. Sorted correlation IDs
    corr_str = ",".join(sorted(set(str(c).strip() for c in supporting_correlation_ids if c)))

    # 14. Canonical parameters JSON
    params_str = json.dumps(parameters, sort_keys=True, separators=(",", ":"))

    payload = "|".join([
        analysis_version.strip(),
        finding_type.strip(),
        entity_type.strip(),
        canonical_eid,
        ws_str,
        we_str,
        ec_str,
        es_str,
        vs_str,
        tx_str,
        net_str,
        uni_str,
        corr_str,
        params_str,
    ])

    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
