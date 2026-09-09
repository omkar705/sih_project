"""Numeric and financial normalizers.

SIH 26146 — NTRO
"""

from decimal import Decimal, InvalidOperation
from typing import Any


def btc_to_satoshis(val: Any) -> int:
    """Convert BTC float, string, or Decimal to exact integer satoshis without precision loss.

    1 BTC = 100,000,000 Satoshis (10^8).
    """
    if val is None:
        return 0
    if isinstance(val, int):
        # Already an integer; check if caller passed satoshis directly or float-as-int
        return val * 100_000_000 if val < 21_000_000 else val
    try:
        # Stringify to avoid binary floating-point roundoff issues
        dec = Decimal(str(val).strip())
        return int(round(dec * Decimal(100_000_000)))
    except (InvalidOperation, ValueError, TypeError) as e:
        raise ValueError(f"Cannot convert amount '{val}' to satoshis: {e}") from e


def satoshis_to_btc(satoshis: int) -> float:
    """Convert exact integer satoshis to standard BTC float."""
    return round(satoshis / 100_000_000.0, 8)


def normalize_port(port: Any) -> int:
    """Validate and cast port value into integer within [1, 65535]."""
    try:
        p = int(str(port).strip())
    except (ValueError, TypeError) as e:
        raise ValueError(f"Port '{port}' cannot be cast to integer: {e}") from e

    if not (1 <= p <= 65535):
        raise ValueError(f"Port '{p}' is outside valid range [1, 65535]")
    return p


def normalize_int(val: Any, field_name: str = "integer") -> int:
    """Cast arbitrary input to integer."""
    try:
        return int(str(val).strip())
    except (ValueError, TypeError) as e:
        raise ValueError(f"Field '{field_name}' with value '{val}' cannot be cast to integer: {e}") from e
