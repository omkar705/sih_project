"""Base validation contracts and context.

SIH 26146 — NTRO
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from app.ingestion.models.quarantine import ValidationCategory


@dataclass(frozen=True)
class ValidationDefect:
    """Diagnostic detail of a validation rule failure."""

    category: ValidationCategory
    error_code: str
    message: str
    field_name: Optional[str] = None
    is_fatal: bool = False


@dataclass
class ValidationResult:
    """Aggregated validation result for a single record."""

    is_valid: bool = True
    defects: List[ValidationDefect] = field(default_factory=list)

    def add_defect(
        self,
        category: ValidationCategory,
        error_code: str,
        message: str,
        field_name: Optional[str] = None,
        is_fatal: bool = False,
    ) -> None:
        """Register a defect and mark record as invalid."""
        self.is_valid = False
        self.defects.append(
            ValidationDefect(
                category=category,
                error_code=error_code,
                message=message,
                field_name=field_name,
                is_fatal=is_fatal,
            )
        )


@dataclass(frozen=True)
class ValidationContext:
    """Contextual metadata passed to validators."""

    record_family: str
    record_index: int
    source_file_name: str
    source_file_sha256: str
    raw_snippet: str
    raw_data: Dict[str, Any]


class BaseValidator(ABC):
    """Abstract interface for ingestion validators."""

    @abstractmethod
    def validate(self, record_data: Dict[str, Any], context: ValidationContext) -> ValidationResult:
        """Execute validation checklist on a record dictionary."""
