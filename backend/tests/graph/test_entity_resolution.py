"""Tests for Phase 5 Entity Resolution and Canonical ID derivation.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from app.graph.models import NodeType
from app.graph.resolver import (
    generate_edge_id,
    generate_node_id,
    normalize_canonical_address,
    normalize_canonical_ip,
    normalize_canonical_txid,
    parse_node_id,
)


def test_normalize_canonical_ip():
    """Verify IP normalization for IPv4 and IPv6."""
    assert normalize_canonical_ip("  192.0.2.10  ") == "192.0.2.10"
    assert normalize_canonical_ip("2001:0DB8:AC10:FE01::") == "2001:0db8:ac10:fe01::"
    assert normalize_canonical_ip("::1") == "::1"


def test_normalize_canonical_txid():
    """Verify TXID normalization enforces lowercase 64-character hex strings."""
    valid_txid = "A" * 64
    assert normalize_canonical_txid(valid_txid) == "a" * 64

    # Invalid length must raise ValueError
    with pytest.raises(ValueError, match="Invalid TXID length"):
        normalize_canonical_txid("abc123")


def test_normalize_canonical_address():
    """Verify Bitcoin address normalization."""
    # Bech32/Bech32m addresses must be lowercase
    assert normalize_canonical_address("BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4") == "bc1qw508d6qejxtdg4y5r3zarvary0c5xw7kv8f3t4"
    assert normalize_canonical_address("tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx") == "tb1qw508d6qejxtdg4y5r3zarvary0c5xw7kxpjzsx"
    # Base58Check addresses preserve exact case
    assert normalize_canonical_address("  1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa  ") == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"


def test_generate_node_id():
    """Verify deterministic node ID formatting: type:canonical_id."""
    ip_node = generate_node_id(NodeType.IP, "198.51.100.25")
    assert ip_node == "ip:198.51.100.25"

    tx_node = generate_node_id(NodeType.TRANSACTION, "B" * 64)
    assert tx_node == f"tx:{('b' * 64)}"

    addr_node = generate_node_id(NodeType.ADDRESS, "3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy")
    assert addr_node == "address:3J98t1WpEZ73CNmQviecrnyiWrnqRhWNLy"


def test_parse_node_id():
    """Verify parsing deterministic node IDs into NodeType and canonical identifier."""
    ntype, raw_id = parse_node_id("ip:192.0.2.1")
    assert ntype == NodeType.IP
    assert raw_id == "192.0.2.1"

    ntype, raw_id = parse_node_id(f"tx:{'c' * 64}")
    assert ntype == NodeType.TRANSACTION
    assert raw_id == "c" * 64

    ntype, raw_id = parse_node_id("address:1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa")
    assert ntype == NodeType.ADDRESS
    assert raw_id == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"

    with pytest.raises(ValueError, match="Malformed node_id"):
        parse_node_id("invalid_no_prefix")

    with pytest.raises(ValueError, match="Unknown node_id prefix"):
        parse_node_id("person:alice")


def test_generate_edge_id_determinism_and_uniqueness():
    """Deterministic edge identity using SHA-256 with application uniqueness
    controls and standard cryptographic collision resistance.
    """
    id1 = generate_edge_id(
        relationship_type="NETWORK_OBSERVED_TRANSACTION",
        source_node_id="ip:192.0.2.1",
        target_node_id=f"tx:{'a' * 64}",
        correlation_id="corr-123",
        extra_discriminator="fp-999",
    )
    id2 = generate_edge_id(
        relationship_type="NETWORK_OBSERVED_TRANSACTION",
        source_node_id="ip:192.0.2.1",
        target_node_id=f"tx:{'a' * 64}",
        correlation_id="corr-123",
        extra_discriminator="fp-999",
    )
    assert id1 == id2
    assert len(id1) == 64  # SHA-256 hex digest

    # Different correlation or discriminator must yield distinct edge ID
    id3 = generate_edge_id(
        relationship_type="NETWORK_OBSERVED_TRANSACTION",
        source_node_id="ip:192.0.2.1",
        target_node_id=f"tx:{'a' * 64}",
        correlation_id="corr-456",
        extra_discriminator="fp-999",
    )
    assert id1 != id3
