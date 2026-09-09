"""Canonical internal data models for validated Bitcoin transaction and network telemetry observations.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

NOTE: In accordance with scientific isolation principles, these canonical analytical models
strictly omit simulation labels (scenario_id, behavioral_label, rationale).
"""

import hashlib
import json
from typing import Any, Dict, List, Optional
import unicodedata
from pydantic import BaseModel, Field

from app.ingestion.models.provenance import RecordProvenance


def _deterministic_serialize(val: Any) -> Any:
    """Recursively convert values to stable deterministic JSON-serializable structures."""
    if isinstance(val, dict):
        return {k: _deterministic_serialize(v) for k, v in sorted(val.items())}
    if isinstance(val, list):
        return [_deterministic_serialize(x) for x in val]
    if isinstance(val, float):
        # Format floats to 8 decimal places (satoshis) to eliminate IEEE 754 precision drift
        return f"{val:.8f}".rstrip("0").rstrip(".") if val != 0.0 else "0.0"
    if isinstance(val, str):
        return unicodedata.normalize("NFC", val)
    return val


class CanonicalRecord(BaseModel):
    """Base class for all canonical observation records."""

    provenance: RecordProvenance = Field(
        ..., description="Deterministic evidence-derived provenance tracking source file and index"
    )

    def to_deterministic_dict(self) -> Dict[str, Any]:
        """Convert model to an ordered dictionary formatted for bitwise-identical serialization."""
        raw_dict = self.model_dump()
        return _deterministic_serialize(raw_dict)

    def compute_canonical_hash(self) -> str:
        """Compute deterministic SHA-256 digest of the canonical record content."""
        det_dict = self.to_deterministic_dict()
        serialized = json.dumps(det_dict, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    class Config:
        frozen = True


class CanonicalUnifiedObservation(CanonicalRecord):
    """Unified flat observation record joining network telemetry and Bitcoin transaction metadata."""

    observation_id: str = Field(..., description="Unique observation identifier")
    timestamp: str = Field(..., description="Normalized UTC ISO-8601 timestamp")
    src_ip: str = Field(..., description="Normalized source IPv4 or IPv6 address")
    dst_ip: str = Field(..., description="Normalized destination IPv4 or IPv6 address")
    src_port: int = Field(..., ge=1, le=65535, description="Source port")
    dst_port: int = Field(..., ge=1, le=65535, description="Destination port")
    txid: Optional[str] = Field(None, description="64-char lowercase hex TXID or None for ambient relay")
    input_addresses: List[str] = Field(default_factory=list, description="Funding Bitcoin addresses")
    output_addresses: List[str] = Field(default_factory=list, description="Recipient Bitcoin addresses")
    amounts: List[float] = Field(default_factory=list, description="Output amounts in BTC")
    amounts_satoshis: List[int] = Field(default_factory=list, description="Exact output amounts in satoshis")
    total_amount: float = Field(..., ge=0.0, description="Total transacted amount in BTC")
    total_amount_satoshis: int = Field(..., ge=0, description="Exact total amount in satoshis")
    fee: float = Field(..., ge=0.0, description="Miner fee in BTC")
    fee_satoshis: int = Field(..., ge=0, description="Exact miner fee in satoshis")
    script_type: str = Field(..., description="Dominant Bitcoin script format (e.g. P2PKH, P2WPKH, P2TR)")
    geo_country: str = Field(..., description="Normalized 2-letter ISO 3166-1 alpha-2 country code")
    asn: int = Field(..., ge=1, description="Autonomous System Number of observer or source")
    observation_type: str = Field(..., description="Observation classification (e.g. blockchain_linked_relay)")


class CanonicalTransaction(CanonicalRecord):
    """Normalized record representing a confirmed Bitcoin blockchain transaction."""

    txid: str = Field(..., description="64-char lowercase hex transaction hash")
    timestamp: str = Field(..., description="Transaction creation/confirmation timestamp (ISO-8601 UTC)")
    fee: float = Field(..., ge=0.0, description="Miner fee in BTC")
    fee_satoshis: int = Field(..., ge=0, description="Miner fee in exact Satoshis")
    total_input: float = Field(..., ge=0.0, description="Sum of funding inputs in BTC")
    total_input_satoshis: int = Field(..., ge=0, description="Sum of funding inputs in Satoshis")
    total_output: float = Field(..., ge=0.0, description="Sum of recipient outputs in BTC")
    total_output_satoshis: int = Field(..., ge=0, description="Sum of recipient outputs in Satoshis")
    input_count: int = Field(..., ge=1, description="Number of spending inputs")
    output_count: int = Field(..., ge=1, description="Number of created outputs")
    script_type: str = Field(..., description="Dominant script type")


class CanonicalTransactionInput(CanonicalRecord):
    """Normalized record representing a single input spending a previous transaction output."""

    txid: str = Field(..., description="64-char hex transaction ID spending the UTXO")
    input_index: int = Field(..., ge=0, description="0-indexed input position in transaction")
    address: str = Field(..., description="Source funding Bitcoin address")
    amount: float = Field(..., ge=0.0, description="Input value in BTC")
    amount_satoshis: int = Field(..., ge=0, description="Input value in exact Satoshis")
    prev_txid: Optional[str] = Field(None, description="Previous transaction hash containing spent UTXO")
    prev_output_index: Optional[int] = Field(None, ge=0, description="Previous output index")


class CanonicalTransactionOutput(CanonicalRecord):
    """Normalized record representing a single created transaction output / UTXO."""

    txid: str = Field(..., description="64-char hex transaction ID creating the output")
    output_index: int = Field(..., ge=0, description="0-indexed output position in transaction")
    address: str = Field(..., description="Recipient Bitcoin address")
    amount: float = Field(..., ge=0.0, description="Output value in BTC")
    amount_satoshis: int = Field(..., ge=0, description="Output value in exact Satoshis")
    script_type: str = Field(..., description="Script format: P2PKH, P2SH, P2WPKH, P2TR")


class CanonicalNetworkObservation(CanonicalRecord):
    """Normalized record representing an observed Bitcoin P2P network telemetry event."""

    observation_id: str = Field(..., description="Unique observation identifier")
    timestamp: str = Field(..., description="Network observation timestamp (ISO-8601 UTC)")
    src_ip: str = Field(..., description="Normalized source IPv4 or IPv6 address")
    dst_ip: str = Field(..., description="Normalized destination IPv4 or IPv6 address")
    src_port: int = Field(..., ge=1, le=65535, description="Source port")
    dst_port: int = Field(..., ge=1, le=65535, description="Destination port")
    txid: Optional[str] = Field(None, description="Associated TXID if correlated to a transaction")
    geo_country: str = Field(..., description="2-letter ISO 3166-1 alpha-2 country code")
    asn: int = Field(..., ge=1, description="Autonomous System Number")
    packet_size_bytes: int = Field(..., ge=40, description="Observed packet size in bytes")
    relay_protocol: str = Field(default="bitcoin-p2p", description="Observed network protocol")


class CanonicalAddress(CanonicalRecord):
    """Normalized record representing a unique observed Bitcoin address."""

    address: str = Field(..., description="Unique Bitcoin address string")
    address_type: str = Field(..., description="Script format (legacy, p2sh, segwit_v0, taproot)")
    first_seen: str = Field(..., description="Earliest activity timestamp (ISO-8601 UTC)")
    last_seen: str = Field(..., description="Latest activity timestamp (ISO-8601 UTC)")
    tx_count: int = Field(..., ge=1, description="Total observed transaction occurrences")
