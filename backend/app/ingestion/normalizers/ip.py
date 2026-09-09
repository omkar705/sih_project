"""IP address normalizers for IPv4 and IPv6.

SIH 26146 — NTRO
"""

import ipaddress
from typing import Any


def normalize_ip(ip_val: Any) -> str:
    """Validate and normalize an IPv4 or IPv6 address string.

    Normalizes IPv4 to standard dotted-decimal (e.g. 192.168.1.1, stripping leading zeros).
    Normalizes IPv6 to compressed RFC 5952 representation.

    Raises:
        ValueError if the IP string is invalid.
    """
    if ip_val is None:
        raise ValueError("IP address cannot be None")

    s = str(ip_val).strip()
    if not s:
        raise ValueError("IP address cannot be empty")

    # Normalize leading zeros in IPv4 octets if present (e.g. 192.168.001.001 -> 192.168.1.1)
    if "." in s and ":" not in s:
        parts = s.split(".")
        if len(parts) == 4 and all(p.isdigit() for p in parts):
            s = ".".join(str(int(p)) for p in parts)

    try:
        ip_obj = ipaddress.ip_address(s)
        return str(ip_obj)
    except ValueError as e:
        raise ValueError(f"Invalid IP address syntax: '{s}': {e}") from e
