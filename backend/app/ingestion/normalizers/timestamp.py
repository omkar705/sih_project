"""ISO-8601 UTC timestamp normalizers.

SIH 26146 — NTRO
"""

from datetime import datetime, timezone
import re
from typing import Any, Tuple

# Pre-compiled ISO timestamp pattern
_ISO_REGEX = re.compile(
    r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?$"
)


def normalize_timestamp(ts: Any) -> Tuple[datetime, str]:
    """Parse string, integer, float, or datetime into a UTC-aware datetime and normalized ISO-8601 UTC string.

    Supports:
    - ISO-8601 strings with Z or timezone offsets
    - Unix epoch timestamps in seconds (float or int)
    - Unix epoch timestamps in milliseconds (> 10^11)

    Returns:
        (datetime_utc, iso_utc_string)
    """
    if ts is None:
        raise ValueError("Timestamp cannot be None")

    if isinstance(ts, datetime):
        if ts.tzinfo is None:
            dt_utc = ts.replace(tzinfo=timezone.utc)
        else:
            dt_utc = ts.astimezone(timezone.utc)
        return dt_utc, dt_utc.isoformat()

    s = str(ts).strip()
    if not s:
        raise ValueError("Timestamp string cannot be empty")

    # Check for Unix epoch numbers (e.g. 1772325802 or 1772325802000)
    try:
        numeric_val = float(s)
        # Distinguish seconds from milliseconds: year 2000 in ms is ~9.46e11
        if numeric_val > 1e11:
            numeric_val /= 1000.0
        dt_utc = datetime.fromtimestamp(numeric_val, tz=timezone.utc)
        return dt_utc, dt_utc.isoformat()
    except (ValueError, OverflowError):
        pass

    # Normalize 'Z' to '+00:00' for standard fromisoformat parsing if needed
    clean_s = s.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(clean_s)
        if dt.tzinfo is None:
            dt_utc = dt.replace(tzinfo=timezone.utc)
        else:
            dt_utc = dt.astimezone(timezone.utc)
        return dt_utc, dt_utc.isoformat()
    except Exception as e:
        raise ValueError(f"Unparseable ISO timestamp '{ts}': {e}") from e
