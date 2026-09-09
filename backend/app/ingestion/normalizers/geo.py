"""Geographic and autonomous system normalizers using embedded offline ISO references.

SIH 26146 — NTRO
"""

from typing import Any

# Embedded offline ISO 3166-1 alpha-2 country codes list (strictly zero network egress)
VALID_ISO_COUNTRIES = frozenset({
    "AF", "AX", "AL", "DZ", "AS", "AD", "AO", "AI", "AQ", "AG", "AR", "AM", "AW", "AU", "AT", "AZ",
    "BS", "BH", "BD", "BB", "BY", "BE", "BZ", "BJ", "BM", "BT", "BO", "BQ", "BA", "BW", "BV", "BR",
    "IO", "BN", "BG", "BF", "BI", "CV", "KH", "CM", "CA", "KY", "CF", "TD", "CL", "CN", "CX", "CC",
    "CO", "KM", "CG", "CD", "CK", "CR", "CI", "HR", "CU", "CW", "CY", "CZ", "DK", "DJ", "DM", "DO",
    "EC", "EG", "SV", "GQ", "ER", "EE", "SZ", "ET", "FK", "FO", "FJ", "FI", "FR", "GF", "PF", "TF",
    "GA", "GM", "GE", "DE", "GH", "GI", "GR", "GL", "GD", "GP", "GU", "GT", "GG", "GN", "GW", "GY",
    "HT", "HM", "VA", "HN", "HK", "HU", "IS", "IN", "ID", "IR", "IQ", "IE", "IM", "IL", "IT", "JM",
    "JP", "JE", "JO", "KZ", "KE", "KI", "KP", "KR", "KW", "KG", "LA", "LV", "LB", "LS", "LR", "LY",
    "LI", "LT", "LU", "MO", "MG", "MW", "MY", "MV", "ML", "MT", "MH", "MQ", "MR", "MU", "YT", "MX",
    "FM", "MD", "MC", "MN", "ME", "MS", "MA", "MZ", "MM", "NA", "NR", "NP", "NL", "NC", "NZ", "NI",
    "NE", "NG", "NU", "NF", "MK", "MP", "NO", "OM", "PK", "PW", "PS", "PA", "PG", "PY", "PE", "PH",
    "PN", "PL", "PT", "PR", "QA", "RE", "RO", "RU", "RW", "BL", "SH", "KN", "LC", "MF", "PM", "VC",
    "WS", "SM", "ST", "SA", "SN", "RS", "SC", "SL", "SG", "SX", "SK", "SI", "SB", "SO", "ZA", "GS",
    "SS", "ES", "LK", "SD", "SR", "SJ", "SE", "CH", "SY", "TW", "TJ", "TZ", "TH", "TL", "TG", "TK",
    "TO", "TT", "TN", "TR", "TM", "TC", "TV", "UG", "UA", "AE", "GB", "US", "UM", "UY", "UZ", "VU",
    "VE", "VN", "VG", "VI", "WF", "EH", "YE", "ZM", "ZW", "UNKNOWN",
})


def normalize_country_code(country_val: Any) -> str:
    """Normalize and validate a 2-letter uppercase ISO country code."""
    if country_val is None:
        return "UNKNOWN"

    s = str(country_val).strip().upper()
    if not s:
        return "UNKNOWN"

    if s not in VALID_ISO_COUNTRIES:
        raise ValueError(f"Invalid or unrecognized ISO 3166-1 alpha-2 country code: '{s}'")
    return s


def normalize_asn(asn_val: Any) -> int:
    """Normalize ASN by stripping optional 'AS' prefix and casting to positive integer."""
    if asn_val is None:
        raise ValueError("ASN cannot be None")

    s = str(asn_val).strip().upper()
    if s.startswith("AS"):
        s = s[2:]

    try:
        val = int(s)
    except (ValueError, TypeError) as e:
        raise ValueError(f"Invalid ASN integer format '{asn_val}': {e}") from e

    if val < 1 or val > 4294967295:
        raise ValueError(f"ASN '{val}' is outside valid 32-bit range [1, 4294967295]")

    return val
