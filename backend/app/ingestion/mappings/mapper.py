"""Schema mapping and automatic record family detection engine.

SIH 26146 — NTRO
"""

from typing import Any, Dict, Optional, Set, Tuple
from app.ingestion.mappings.alias_registry import resolve_canonical_alias

# Ground-truth simulation labels that MUST NEVER be imported into analytical schemas
FORBIDDEN_GROUND_TRUTH_KEYS = frozenset({
    "scenario_id",
    "scenario_category",
    "behavioral_label",
    "rationale",
    "ground_truth",
})


class SchemaMapper:
    """Translates arbitrary raw key-value dictionaries into canonical fields and detects record family."""

    @staticmethod
    def map_record(
        raw_dict: Dict[str, Any], schema_override: Optional[str] = None
    ) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
        """Map raw dictionary to canonical fields, stripping ground-truth labels.

        Returns:
            (mapped_canonical_dict, detected_record_family, unmapped_extra_attributes)
        """
        mapped: Dict[str, Any] = {}
        extra: Dict[str, Any] = {}

        for raw_k, raw_v in raw_dict.items():
            if raw_k is None:
                continue
            cleaned_k = str(raw_k).strip()

            # Strict Ground-Truth Isolation: explicitly discard forbidden simulation labels
            if cleaned_k.lower() in FORBIDDEN_GROUND_TRUTH_KEYS:
                continue

            canonical_k = resolve_canonical_alias(cleaned_k)
            # If canonical_k is recognized canonical name
            if canonical_k != cleaned_k:
                mapped[canonical_k] = raw_v
            else:
                # Check if it's already a standard canonical field
                standard_fields = {
                    "txid", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port",
                    "input_addresses", "output_addresses", "amount", "amounts",
                    "total_amount", "total_input", "total_output", "input_count", "output_count",
                    "input_index", "output_index", "prev_txid", "prev_output_index",
                    "fee", "script_type", "geo_country", "asn", "observation_id",
                    "observation_type", "address", "address_type", "first_seen", "last_seen",
                    "tx_count", "packet_size_bytes", "relay_protocol"
                }
                if canonical_k in standard_fields:
                    mapped[canonical_k] = raw_v
                else:
                    extra[cleaned_k] = raw_v

        # Determine record family
        family = schema_override or SchemaMapper.detect_family(mapped)
        return mapped, family, extra

    @staticmethod
    def detect_family(mapped_keys: Dict[str, Any]) -> str:
        """Infer canonical record family from the presence of distinctive key sets."""
        keys: Set[str] = set(mapped_keys.keys())

        # 1. Unified observation: has network IP + transaction amounts/addresses
        if "src_ip" in keys and ("input_addresses" in keys or "output_addresses" in keys or "total_amount" in keys):
            return "unified_observation"

        # 2. Pure network telemetry
        if "src_ip" in keys and "dst_ip" in keys and "src_port" in keys and "total_input" not in keys:
            return "network_observation"

        # 3. Full transaction
        if "txid" in keys and "total_input" in keys and "total_output" in keys:
            return "transaction"

        # 4. Transaction input
        if "txid" in keys and "input_index" in keys and "address" in keys:
            return "transaction_input"

        # 5. Transaction output
        if "txid" in keys and "output_index" in keys and "address" in keys:
            return "transaction_output"

        # 6. Address catalog
        if "address" in keys and "tx_count" in keys:
            return "address"

        # Default fallback
        if "src_ip" in keys:
            return "network_observation"
        if "txid" in keys:
            return "transaction"
        if "address" in keys:
            return "address"

        return "unified_observation"
