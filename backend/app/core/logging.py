"""Structured logging configuration for investigative intelligence platform.

Features:
- Standardized logging format across all modules.
- Explicit sanitization of sensitive values (passwords, secret keys).
- Offline diagnostic indicators.
"""

import json
import logging
import re
import sys
from typing import Any, Dict


# Patterns to redact sensitive credentials from log strings
SENSITIVE_PATTERNS = [
    (re.compile(r'(password|secret|token|key)\s*[:=]\s*["\']?([^"\'\s,]+)', re.IGNORECASE), r'\1=***REDACTED***'),
    (re.compile(r'postgresql://([^:]+):([^@]+)@', re.IGNORECASE), r'postgresql://\1:***REDACTED***@'),
]


class RedactingFormatter(logging.Formatter):
    """Logging formatter that sanitizes credentials before writing to stream."""

    def format(self, record: logging.LogRecord) -> str:
        original_msg = super().format(record)
        sanitized_msg = original_msg
        for pattern, replacement in SENSITIVE_PATTERNS:
            sanitized_msg = pattern.sub(replacement, sanitized_msg)
        return sanitized_msg


class JsonFormatter(logging.Formatter):
    """Structured JSON formatter for production container environments."""

    def format(self, record: logging.LogRecord) -> str:
        log_obj: Dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)

        # Sanitize serialized JSON
        serialized = json.dumps(log_obj)
        for pattern, replacement in SENSITIVE_PATTERNS:
            serialized = pattern.sub(replacement, serialized)
        return serialized


def setup_logging(log_level: str = "INFO", log_format: str = "console") -> logging.Logger:
    """Initialize root logger with appropriate formatter and level."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove existing handlers to avoid duplicate output
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(numeric_level)

    if log_format.lower() == "json":
        stream_handler.setFormatter(JsonFormatter())
    else:
        fmt = "%(asctime)s [%(levelname)s] [%(name)s] %(message)s"
        stream_handler.setFormatter(RedactingFormatter(fmt, datefmt="%Y-%m-%d %H:%M:%S"))

    root_logger.addHandler(stream_handler)

    # Silence overly verbose external loggers if any
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

    logger = logging.getLogger("btc_intel.platform")
    logger.info("Logging initialized with level: %s (format: %s)", log_level, log_format)
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a scoped logger for a component."""
    return logging.getLogger(f"btc_intel.platform.{name}")
