"""Bitcoin-specific domain normalizers: TXIDs, addresses, and script types.

SIH 26146 — NTRO
"""

import re
from typing import Any, List, Optional, Tuple
from app.ingestion.normalizers.numeric import btc_to_satoshis, satoshis_to_btc

_TXID_HEX_REGEX = re.compile(r"^[0-9a-fA-F]{64}$")
_SCRIPT_TYPE_MAP = {
    "P2PKH": "P2PKH",
    "LEGACY": "P2PKH",
    "P2SH": "P2SH",
    "P2WPKH": "P2WPKH",
    "SEGWIT_V0": "P2WPKH",
    "P2WSH": "P2WSH",
    "P2TR": "P2TR",
    "TAPROOT": "P2TR",
    "NONE": "NONE",
}


def normalize_txid(txid_val: Any) -> Optional[str]:
    """Validate and normalize a 64-char transaction ID into lowercase hex.

    Returns None for empty strings or 'UNLINKED_AMBIENT' (for ambient relay traffic).
    """
    if txid_val is None:
        return None

    s = str(txid_val).strip()
    if not s or s == "UNLINKED_AMBIENT" or s == "null" or s == "None":
        return None

    # Strip optional 0x prefix if present
    if s.startswith("0x") or s.startswith("0X"):
        s = s[2:]

    if not _TXID_HEX_REGEX.match(s):
        raise ValueError(f"Invalid TXID hex format: '{txid_val}' (expected 64 hexadecimal characters)")

    return s.lower()


def normalize_address(addr_val: Any) -> str:
    """Trim and sanitize a Bitcoin address string."""
    if addr_val is None:
        raise ValueError("Bitcoin address cannot be None")

    s = str(addr_val).strip()
    if not s:
        raise ValueError("Bitcoin address cannot be empty")
    return s


def normalize_address_list(val: Any) -> List[str]:
    """Normalize a multi-address field (delimited string or list) into a list of clean addresses."""
    if val is None:
        return []

    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]

    s = str(val).strip()
    if not s:
        return []

    # Split on semicolon, comma, or pipe
    delimiters = [";", ",", "|"]
    for d in delimiters:
        if d in s:
            parts = [p.strip() for p in s.split(d)]
            return [p for p in parts if p]

    return [s]


def normalize_amount_list(val: Any) -> Tuple[List[float], List[int]]:
    """Normalize a multi-amount field (delimited string or list) into BTC floats and satoshi ints."""
    if val is None:
        return [], []

    raw_items: List[Any] = []
    if isinstance(val, list):
        raw_items = val
    else:
        s = str(val).strip()
        if not s:
            return [], []
        for d in [";", ",", "|"]:
            if d in s:
                raw_items = [p.strip() for p in s.split(d) if p.strip()]
                break
        if not raw_items:
            raw_items = [s]

    btc_list: List[float] = []
    sat_list: List[int] = []
    for item in raw_items:
        sat = btc_to_satoshis(item)
        sat_list.append(sat)
        btc_list.append(satoshis_to_btc(sat))

    return btc_list, sat_list


def normalize_script_type(st_val: Any) -> str:
    """Standardize Bitcoin script type to canonical uppercase designation."""
    if st_val is None:
        return "UNKNOWN"

    s = str(st_val).strip().upper()
    return _SCRIPT_TYPE_MAP.get(s, s if s else "UNKNOWN")
