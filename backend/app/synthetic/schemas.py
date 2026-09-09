"""Data contract schemas for synthetic Bitcoin transactions and network observations.

SIH 26146 — NTRO
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class TransactionInputRecord(BaseModel):
    """Normalized record representing a single transaction input (spending a previous output)."""

    txid: str = Field(..., description="64-char hex transaction ID")
    input_index: int = Field(..., description="0-indexed position in transaction inputs")
    address: str = Field(..., description="Source Bitcoin address")
    amount: float = Field(..., ge=0.0, description="Input amount in BTC")
    amount_satoshis: int = Field(..., ge=0, description="Input amount in Satoshis (1 BTC = 100M sat)")
    prev_txid: Optional[str] = Field(None, description="Previous transaction hash spent by this input")
    prev_output_index: Optional[int] = Field(None, ge=0, description="Previous output index")


class TransactionOutputRecord(BaseModel):
    """Normalized record representing a single transaction output."""

    txid: str = Field(..., description="64-char hex transaction ID")
    output_index: int = Field(..., description="0-indexed position in transaction outputs")
    address: str = Field(..., description="Recipient Bitcoin address")
    amount: float = Field(..., ge=0.0, description="Output amount in BTC")
    amount_satoshis: int = Field(..., ge=0, description="Output amount in Satoshis")
    script_type: str = Field(..., description="Bitcoin script type (P2PKH, P2SH, P2WPKH, P2TR)")


class TransactionRecord(BaseModel):
    """Normalized record representing a validated Bitcoin transaction."""

    txid: str = Field(..., description="64-char hex transaction ID")
    timestamp: str = Field(..., description="Transaction creation/confirmation timestamp (ISO-8601 UTC)")
    fee: float = Field(..., ge=0.0, description="Transaction miner fee in BTC")
    fee_satoshis: int = Field(..., ge=0, description="Transaction miner fee in Satoshis")
    total_input: float = Field(..., ge=0.0, description="Sum of all input values in BTC")
    total_output: float = Field(..., ge=0.0, description="Sum of all output values in BTC")
    input_count: int = Field(..., ge=1, description="Number of inputs")
    output_count: int = Field(..., ge=1, description="Number of outputs")
    script_type: str = Field(..., description="Dominant script type")
    scenario_id: str = Field(..., description="Internal generator scenario identifier")


class NetworkObservationRecord(BaseModel):
    """Normalized record representing an observed Bitcoin network P2P packet / telemetry event."""

    observation_id: str = Field(..., description="Unique synthetic observation identifier")
    timestamp: str = Field(..., description="Network observation timestamp (ISO-8601 UTC)")
    src_ip: str = Field(..., description="Source IPv4 address")
    dst_ip: str = Field(..., description="Destination IPv4 address")
    src_port: int = Field(..., ge=1, le=65535, description="Source port")
    dst_port: int = Field(..., ge=1, le=65535, description="Destination port (typically 8333)")
    txid: Optional[str] = Field(None, description="Associated TXID if payload correlates to a transaction")
    geo_country: str = Field(..., description="ISO 3166-1 alpha-2 country code of observer/source")
    asn: int = Field(..., ge=1, description="Autonomous System Number of observer/source")
    packet_size_bytes: int = Field(..., ge=40, description="Observed network payload size in bytes")
    relay_protocol: str = Field(default="bitcoin-p2p", description="Network protocol observed")
    scenario_id: str = Field(..., description="Internal generator scenario identifier")


class AddressRecord(BaseModel):
    """Normalized record cataloging unique synthetic wallet addresses."""

    address: str = Field(..., description="Bitcoin address string")
    address_type: str = Field(..., description="Script format: legacy, segwit_v0, taproot, p2sh")
    first_seen: str = Field(..., description="Earliest activity timestamp (ISO-8601 UTC)")
    last_seen: str = Field(..., description="Latest activity timestamp (ISO-8601 UTC)")
    tx_count: int = Field(..., ge=1, description="Total transactions involving address")


class UnifiedObservationRecord(BaseModel):
    """SIH-required unified observation schema joining network and blockchain layers."""

    observation_id: str
    timestamp: str
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    txid: str
    input_addresses: str
    output_addresses: str
    amounts: str
    total_amount: float
    fee: float
    script_type: str
    geo_country: str
    asn: int
    observation_type: str


class GroundTruthRecord(BaseModel):
    """Ground truth metadata record stored strictly isolated from analytical features.
    
    WARNING: GROUND TRUTH != MODEL INPUT.
    These behavioral simulation labels exist solely for validation and evaluation.
    """

    entity_type: str = Field(..., description="Entity category: transaction, address, network_observation")
    entity_id: str = Field(..., description="Target entity identifier (TXID, address, or observation_id)")
    scenario_id: str = Field(..., description="Scenario identifier (e.g., burst_activity, normal_low_frequency)")
    scenario_category: str = Field(..., description="'benign' or 'suspicious_like'")
    behavioral_label: str = Field(..., description="Descriptive behavioral simulation label")
    rationale: str = Field(..., description="Synthetic generation rationale and injected signals")


class DatasetManifest(BaseModel):
    """Audit manifest documenting generation parameters, integrity hashes, and disclaimers."""

    manifest_version: str
    dataset_version: str
    generator_version: str
    seed: int
    generation_timestamp: str
    time_window_start: str
    time_window_end: str
    scenario_counts: Dict[str, int]
    entity_counts: Dict[str, int]
    record_counts: Dict[str, int]
    file_hashes: Dict[str, str]
    validation_status: Dict[str, str]
    scientific_disclaimer: str
