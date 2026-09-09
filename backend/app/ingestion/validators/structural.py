"""Tier 2: Structural validation checking data formatting, regex patterns, and domain constraints.

SIH 26146 — NTRO
"""

import ipaddress
import re
from typing import Any, Dict
from app.ingestion.models.quarantine import ErrorCode, ValidationCategory
from app.ingestion.normalizers.geo import VALID_ISO_COUNTRIES
from app.ingestion.validators.base import BaseValidator, ValidationContext, ValidationResult

_TXID_REGEX = re.compile(r"^[0-9a-fA-F]{64}$")
_LEGACY_ADDR_REGEX = re.compile(r"^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$")
_BECH32_ADDR_REGEX = re.compile(r"^bc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{38,90}$", re.IGNORECASE)


class StructuralValidator(BaseValidator):
    """Verifies that individual field values satisfy structural syntactic constraints.

    Evaluated conditionally on the presence of fields to avoid penalizing record families
    that do not possess specific domain attributes.
    """

    def validate(self, record_data: Dict[str, Any], context: ValidationContext) -> ValidationResult:
        result = ValidationResult()

        # 1. IP Validation
        for ip_field in ["src_ip", "dst_ip"]:
            if ip_field in record_data and record_data[ip_field] is not None:
                val = str(record_data[ip_field]).strip()
                if val:
                    try:
                        ipaddress.ip_address(val)
                    except ValueError:
                        result.add_defect(
                            category=ValidationCategory.STRUCTURAL,
                            error_code=ErrorCode.ERR_INVALID_IP_SYNTAX,
                            message=f"Invalid IP address syntax '{val}' in field '{ip_field}'",
                            field_name=ip_field,
                        )

        # 2. Port Validation
        for port_field in ["src_port", "dst_port"]:
            if port_field in record_data and record_data[port_field] is not None:
                val = record_data[port_field]
                try:
                    p = int(str(val).strip())
                    if not (1 <= p <= 65535):
                        result.add_defect(
                            category=ValidationCategory.STRUCTURAL,
                            error_code=ErrorCode.ERR_PORT_OUT_OF_BOUNDS,
                            message=f"Port value '{p}' in '{port_field}' is outside valid range [1, 65535]",
                            field_name=port_field,
                        )
                except (ValueError, TypeError):
                    result.add_defect(
                        category=ValidationCategory.STRUCTURAL,
                        error_code=ErrorCode.ERR_PORT_OUT_OF_BOUNDS,
                        message=f"Non-integer port value '{val}' in field '{port_field}'",
                        field_name=port_field,
                    )

        # 3. TXID Validation
        if "txid" in record_data and record_data["txid"] is not None:
            raw_txid = str(record_data["txid"]).strip()
            # Allow UNLINKED_AMBIENT / empty for ambient gossip
            if raw_txid and raw_txid not in ("UNLINKED_AMBIENT", "null", "None"):
                clean_txid = raw_txid[2:] if raw_txid.startswith(("0x", "0X")) else raw_txid
                if not _TXID_REGEX.match(clean_txid):
                    result.add_defect(
                        category=ValidationCategory.STRUCTURAL,
                        error_code=ErrorCode.ERR_INVALID_TXID_FORMAT,
                        message=f"TXID '{raw_txid}' does not match 64-hex character pattern",
                        field_name="txid",
                    )

        # 4. Country Code Validation
        if "geo_country" in record_data and record_data["geo_country"] is not None:
            c = str(record_data["geo_country"]).strip().upper()
            if c and c not in VALID_ISO_COUNTRIES:
                result.add_defect(
                    category=ValidationCategory.STRUCTURAL,
                    error_code=ErrorCode.ERR_INVALID_COUNTRY_CODE,
                    message=f"Country code '{c}' is not a recognized ISO 3166-1 alpha-2 code",
                    field_name="geo_country",
                )

        # 5. ASN Validation
        if "asn" in record_data and record_data["asn"] is not None:
            raw_asn = str(record_data["asn"]).strip().upper()
            if raw_asn.startswith("AS"):
                raw_asn = raw_asn[2:]
            try:
                asn_int = int(raw_asn)
                if asn_int < 1 or asn_int > 4294967295:
                    result.add_defect(
                        category=ValidationCategory.STRUCTURAL,
                        error_code=ErrorCode.ERR_INVALID_ASN,
                        message=f"ASN '{asn_int}' outside valid range [1, 4294967295]",
                        field_name="asn",
                    )
            except (ValueError, TypeError):
                result.add_defect(
                    category=ValidationCategory.STRUCTURAL,
                    error_code=ErrorCode.ERR_INVALID_ASN,
                    message=f"Non-integer ASN value '{record_data['asn']}'",
                    field_name="asn",
                )

        # 6. Bitcoin Address Structural Check
        for addr_field in ["address"]:
            if addr_field in record_data and record_data[addr_field] is not None:
                addr_str = str(record_data[addr_field]).strip()
                if addr_str and not (_LEGACY_ADDR_REGEX.match(addr_str) or _BECH32_ADDR_REGEX.match(addr_str)):
                    result.add_defect(
                        category=ValidationCategory.STRUCTURAL,
                        error_code=ErrorCode.ERR_INVALID_BITCOIN_ADDRESS,
                        message=f"Address '{addr_str}' does not conform to recognized Bitcoin address formats",
                        field_name=addr_field,
                    )

        return result
