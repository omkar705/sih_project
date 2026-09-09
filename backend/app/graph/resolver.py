"""Deterministic entity identity resolution and canonical ID generation for Phase 5.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Deterministic Node Identity:
   The exact same PostgreSQL evidence state produces the exact same node IDs.
   Format:
   - IP: ip:<canonical_ip>
   - Transaction: tx:<canonical_txid>
   - Address: address:<canonical_address>
2. Deterministic Edge Identity:
   Uses SHA-256 over relationship type, endpoints, intermediate entity, and supporting
   correlation identity.
   Standard Phrasing:
   "Deterministic edge identity using SHA-256 with application uniqueness
   controls and standard cryptographic collision resistance."
"""

import hashlib
from typing import Optional

from app.graph.models import NodeType


def normalize_canonical_ip(ip_str: str) -> str:
    """Normalize IP address string deterministically."""
    cleaned = ip_str.strip()
    # If IPv6, canonicalize to lowercase
    if ":" in cleaned:
        return cleaned.lower()
    return cleaned


def normalize_canonical_txid(txid_str: str) -> str:
    """Normalize Bitcoin transaction TXID deterministically to lowercase 64-char string."""
    cleaned = txid_str.strip().lower()
    if len(cleaned) != 64:
        raise ValueError(f"Invalid TXID length {len(cleaned)} for '{txid_str}'. Must be 64 characters.")
    return cleaned


def normalize_canonical_address(addr_str: str) -> str:
    """Normalize Bitcoin address deterministically."""
    cleaned = addr_str.strip()
    # Bech32/Bech32m addresses (bc1...) are lowercase in canonical form
    if cleaned.lower().startswith("bc1") or cleaned.lower().startswith("tb1"):
        return cleaned.lower()
    return cleaned


def generate_node_id(node_type: NodeType, canonical_identifier: str) -> str:
    """Generate globally deterministic node ID from entity type and canonical identifier.
    
    Examples:
        generate_node_id(NodeType.IP, "192.0.2.10") -> "ip:192.0.2.10"
        generate_node_id(NodeType.TRANSACTION, "ABC...") -> "tx:abc..."
        generate_node_id(NodeType.ADDRESS, "1A1zP...") -> "address:1A1zP..."
    """
    if node_type == NodeType.IP:
        norm_id = normalize_canonical_ip(canonical_identifier)
        return f"ip:{norm_id}"
    elif node_type == NodeType.TRANSACTION:
        norm_id = normalize_canonical_txid(canonical_identifier)
        return f"tx:{norm_id}"
    elif node_type == NodeType.ADDRESS:
        norm_id = normalize_canonical_address(canonical_identifier)
        return f"address:{norm_id}"
    else:
        raise ValueError(f"Unsupported node type: {node_type}")


def parse_node_id(node_id: str) -> tuple[NodeType, str]:
    """Parse a deterministic node ID into its NodeType and canonical identifier."""
    parts = node_id.split(":", 1)
    if len(parts) != 2:
        raise ValueError(f"Malformed node_id: '{node_id}'. Must follow prefix:identifier format.")
    prefix, raw_id = parts
    prefix_map = {
        "ip": NodeType.IP,
        "tx": NodeType.TRANSACTION,
        "address": NodeType.ADDRESS,
    }
    if prefix not in prefix_map:
        raise ValueError(f"Unknown node_id prefix '{prefix}' in '{node_id}'.")
    return prefix_map[prefix], raw_id


def generate_edge_id(
    relationship_type: str,
    source_node_id: str,
    target_node_id: str,
    intermediate_id: Optional[str] = None,
    correlation_id: Optional[str] = None,
    extra_discriminator: Optional[str] = None,
) -> str:
    """Deterministic edge identity using SHA-256 with application uniqueness
    controls and standard cryptographic collision resistance.
    """
    parts = [
        relationship_type.strip(),
        source_node_id.strip(),
        target_node_id.strip(),
        (intermediate_id or "").strip(),
        (correlation_id or "").strip(),
        (extra_discriminator or "").strip(),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
