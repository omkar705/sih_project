"""Tier 3: Semantic validation enforcing business logic, non-negativity, and value conservation.

SIH 26146 — NTRO
"""

from datetime import datetime, timezone, timedelta
from typing import Any, Dict
from app.ingestion.models.quarantine import ErrorCode, ValidationCategory
from app.ingestion.normalizers.numeric import btc_to_satoshis
from app.ingestion.normalizers.timestamp import normalize_timestamp
from app.ingestion.validators.base import BaseValidator, ValidationContext, ValidationResult

_BITCOIN_GENESIS_UTC = datetime(2009, 1, 3, 18, 15, 5, tzinfo=timezone.utc)


class SemanticValidator(BaseValidator):
    """Verifies domain and financial semantic consistency.

    CRITICAL RECORD-FAMILY BEHAVIOR:
    - Financial conservation (total_input == total_output + fee) is strictly conditioned on the
      presence of all required totals in a 'transaction' record.
    - Network observations and single UTXOs (inputs/outputs) are NEVER subjected to transaction
      conservation rules.
    """

    def validate(self, record_data: Dict[str, Any], context: ValidationContext) -> ValidationResult:
        result = ValidationResult()

        # 1. Non-negativity rules for financial amounts and fees
        for amt_field in ["amount", "total_amount", "total_input", "total_output"]:
            if amt_field in record_data and record_data[amt_field] is not None:
                try:
                    sat = btc_to_satoshis(record_data[amt_field])
                    if sat < 0:
                        result.add_defect(
                            category=ValidationCategory.SEMANTIC,
                            error_code=ErrorCode.ERR_NEGATIVE_AMOUNT,
                            message=f"Negative financial value '{record_data[amt_field]}' in field '{amt_field}'",
                            field_name=amt_field,
                        )
                except ValueError:
                    pass  # Syntactic/structural validator handles uncastable values

        if "fee" in record_data and record_data["fee"] is not None:
            try:
                fee_sat = btc_to_satoshis(record_data["fee"])
                if fee_sat < 0:
                    result.add_defect(
                        category=ValidationCategory.SEMANTIC,
                        error_code=ErrorCode.ERR_NEGATIVE_FEE,
                        message=f"Negative miner fee '{record_data['fee']}'",
                        field_name="fee",
                    )
            except ValueError:
                pass

        # 2. Timestamp temporal sanity (not before genesis, not > 24h into future)
        if "timestamp" in record_data and record_data["timestamp"] is not None:
            try:
                dt_utc, _ = normalize_timestamp(record_data["timestamp"])
                if dt_utc < _BITCOIN_GENESIS_UTC:
                    result.add_defect(
                        category=ValidationCategory.SEMANTIC,
                        error_code=ErrorCode.ERR_TIMESTAMP_OUT_OF_BOUNDS,
                        message=f"Timestamp '{dt_utc.isoformat()}' predates Bitcoin Genesis block (2009-01-03)",
                        field_name="timestamp",
                    )
                # Max 24h into future
                max_future = datetime.now(timezone.utc) + timedelta(hours=24)
                if dt_utc > max_future:
                    result.add_defect(
                        category=ValidationCategory.SEMANTIC,
                        error_code=ErrorCode.ERR_TIMESTAMP_OUT_OF_BOUNDS,
                        message=f"Timestamp '{dt_utc.isoformat()}' is unreasonably far in the future",
                        field_name="timestamp",
                    )
            except ValueError as e:
                result.add_defect(
                    category=ValidationCategory.STRUCTURAL,
                    error_code=ErrorCode.ERR_INVALID_TIMESTAMP_FORMAT,
                    message=str(e),
                    field_name="timestamp",
                )

        # 3. Address temporal ordering: first_seen <= last_seen
        if context.record_family == "address":
            fs = record_data.get("first_seen")
            ls = record_data.get("last_seen")
            if fs and ls:
                try:
                    dt_fs, _ = normalize_timestamp(fs)
                    dt_ls, _ = normalize_timestamp(ls)
                    if dt_fs > dt_ls:
                        result.add_defect(
                            category=ValidationCategory.SEMANTIC,
                            error_code=ErrorCode.ERR_INCONSISTENT_TIMESTAMPS,
                            message=f"Address first_seen ({fs}) is later than last_seen ({ls})",
                            field_name="first_seen",
                        )
                except ValueError:
                    pass

        # 4. Financial Conservation Check (Conditioned on Record Family)
        if context.record_family == "transaction":
            tin = record_data.get("total_input")
            tout = record_data.get("total_output")
            fee = record_data.get("fee")

            if tin is not None and tout is not None and fee is not None:
                try:
                    sat_in = btc_to_satoshis(tin)
                    sat_out = btc_to_satoshis(tout)
                    sat_fee = btc_to_satoshis(fee)

                    # Conservation in satoshis: sum(inputs) == sum(outputs) + fee
                    # Allow up to 100 satoshis (1e-6 BTC) for rounding margin
                    diff_sat = abs(sat_in - (sat_out + sat_fee))
                    if diff_sat > 100:
                        result.add_defect(
                            category=ValidationCategory.SEMANTIC,
                            error_code=ErrorCode.ERR_VALUE_CONSERVATION_VIOLATED,
                            message=(
                                f"Financial conservation violated: Total Input ({tin} BTC) != "
                                f"Total Output ({tout} BTC) + Fee ({fee} BTC), difference: {diff_sat} satoshis"
                            ),
                            field_name="total_input",
                        )
                except ValueError:
                    pass

        return result
