"""Tier 4: Cross-record and batch validation checking for duplicates within a batch.

SIH 26146 — NTRO
"""

from typing import Any, Dict, Set, Tuple
from app.ingestion.models.quarantine import ErrorCode, ValidationCategory
from app.ingestion.validators.base import BaseValidator, ValidationContext, ValidationResult


class CrossRecordValidator(BaseValidator):
    """Tracks identity keys within an ingestion batch to detect duplicate observations.

    Keyed conditionally by record family.
    """

    def __init__(self) -> None:
        self.seen_txids: Set[str] = set()
        self.seen_observation_ids: Set[str] = set()
        self.seen_network_tuples: Set[Tuple[str, str, int, int, str]] = set()
        self.seen_inputs: Set[Tuple[str, int]] = set()
        self.seen_outputs: Set[Tuple[str, int]] = set()
        self.seen_addresses: Set[str] = set()

    def reset(self) -> None:
        """Reset internal state for a new batch."""
        self.seen_txids.clear()
        self.seen_observation_ids.clear()
        self.seen_network_tuples.clear()
        self.seen_inputs.clear()
        self.seen_outputs.clear()
        self.seen_addresses.clear()

    def validate(self, record_data: Dict[str, Any], context: ValidationContext) -> ValidationResult:
        result = ValidationResult()
        family = context.record_family

        # 1. Transaction duplicates
        if family == "transaction":
            txid = str(record_data.get("txid", "")).strip().lower()
            if txid:
                if txid in self.seen_txids:
                    result.add_defect(
                        category=ValidationCategory.CROSS_RECORD,
                        error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                        message=f"Duplicate transaction ID '{txid}' detected within batch",
                        field_name="txid",
                    )
                else:
                    self.seen_txids.add(txid)

        # 2. Unified observation duplicates
        elif family == "unified_observation":
            obs_id = str(record_data.get("observation_id", "")).strip()
            if obs_id:
                if obs_id in self.seen_observation_ids:
                    result.add_defect(
                        category=ValidationCategory.CROSS_RECORD,
                        error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                        message=f"Duplicate observation_id '{obs_id}' detected within batch",
                        field_name="observation_id",
                    )
                else:
                    self.seen_observation_ids.add(obs_id)

        # 3. Network observation duplicates
        elif family == "network_observation":
            obs_id = str(record_data.get("observation_id", "")).strip()
            if obs_id:
                if obs_id in self.seen_observation_ids:
                    result.add_defect(
                        category=ValidationCategory.CROSS_RECORD,
                        error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                        message=f"Duplicate observation_id '{obs_id}' detected in network observations",
                        field_name="observation_id",
                    )
                else:
                    self.seen_observation_ids.add(obs_id)

            # Check network 5-tuple + timestamp duplicate
            src_ip = str(record_data.get("src_ip", "")).strip()
            dst_ip = str(record_data.get("dst_ip", "")).strip()
            src_port = record_data.get("src_port")
            dst_port = record_data.get("dst_port")
            ts = str(record_data.get("timestamp", "")).strip()
            if src_ip and dst_ip and src_port is not None and dst_port is not None and ts:
                try:
                    tup = (src_ip, dst_ip, int(src_port), int(dst_port), ts)
                    if tup in self.seen_network_tuples:
                        result.add_defect(
                            category=ValidationCategory.CROSS_RECORD,
                            error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                            message=f"Duplicate network observation tuple (src={src_ip}:{src_port}, dst={dst_ip}:{dst_port}, time={ts})",
                            field_name="src_ip",
                        )
                    else:
                        self.seen_network_tuples.add(tup)
                except (ValueError, TypeError):
                    pass

        # 4. Transaction input duplicates: (txid, input_index)
        elif family == "transaction_input":
            txid = str(record_data.get("txid", "")).strip().lower()
            idx = record_data.get("input_index")
            if txid and idx is not None:
                try:
                    in_tup = (txid, int(idx))
                    if in_tup in self.seen_inputs:
                        result.add_defect(
                            category=ValidationCategory.CROSS_RECORD,
                            error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                            message=f"Duplicate input index ({txid}, {idx}) in transaction inputs",
                            field_name="input_index",
                        )
                    else:
                        self.seen_inputs.add(in_tup)
                except (ValueError, TypeError):
                    pass

        # 5. Transaction output duplicates: (txid, output_index)
        elif family == "transaction_output":
            txid = str(record_data.get("txid", "")).strip().lower()
            idx = record_data.get("output_index")
            if txid and idx is not None:
                try:
                    out_tup = (txid, int(idx))
                    if out_tup in self.seen_outputs:
                        result.add_defect(
                            category=ValidationCategory.CROSS_RECORD,
                            error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                            message=f"Duplicate output index ({txid}, {idx}) in transaction outputs",
                            field_name="output_index",
                        )
                    else:
                        self.seen_outputs.add(out_tup)
                except (ValueError, TypeError):
                    pass

        # 6. Address duplicates
        elif family == "address":
            addr = str(record_data.get("address", "")).strip()
            if addr:
                if addr in self.seen_addresses:
                    result.add_defect(
                        category=ValidationCategory.CROSS_RECORD,
                        error_code=ErrorCode.ERR_DUPLICATE_RECORD,
                        message=f"Duplicate address '{addr}' detected in address directory",
                        field_name="address",
                    )
                else:
                    self.seen_addresses.add(addr)

        return result
