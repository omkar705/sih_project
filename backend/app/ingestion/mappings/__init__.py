"""Package exports for mapping engine."""

from app.ingestion.mappings.alias_registry import resolve_canonical_alias, RAW_TO_CANONICAL
from app.ingestion.mappings.mapper import SchemaMapper, FORBIDDEN_GROUND_TRUTH_KEYS

__all__ = [
    "resolve_canonical_alias",
    "RAW_TO_CANONICAL",
    "SchemaMapper",
    "FORBIDDEN_GROUND_TRUTH_KEYS",
]
