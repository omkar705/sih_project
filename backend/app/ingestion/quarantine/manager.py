"""Quarantine manager for collecting, cataloging, and exporting isolated invalid records.

SIH 26146 — NTRO
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List, Optional
import uuid

from app.ingestion.models.quarantine import QuarantinedRecord, ValidationCategory
from app.ingestion.validators.base import ValidationDefect


class QuarantineManager:
    """Manages the lifecycle of quarantined records within an ingestion session."""

    def __init__(self) -> None:
        self._records: List[QuarantinedRecord] = []
        self._counts_by_code: Dict[str, int] = {}
        self._counts_by_category: Dict[str, int] = {}

    @property
    def total_quarantined(self) -> int:
        return len(self._records)

    @property
    def records(self) -> List[QuarantinedRecord]:
        return list(self._records)

    @property
    def error_summary(self) -> Dict[str, int]:
        return dict(self._counts_by_code)

    def record_defect(
        self,
        defect: ValidationDefect,
        source_file_sha256: str,
        source_file_name: str,
        source_record_index: Optional[int],
        source_record_identifier: Optional[str],
        raw_snippet: str,
    ) -> QuarantinedRecord:
        """Create and store a QuarantinedRecord from a ValidationDefect."""
        q_rec = QuarantinedRecord(
            quarantine_id=str(uuid.uuid4()),
            source_file_sha256=source_file_sha256,
            source_file_name=source_file_name,
            source_record_index=source_record_index,
            source_record_identifier=source_record_identifier,
            validation_category=defect.category,
            error_code=defect.error_code,
            error_message=defect.message,
            field_name=defect.field_name,
            raw_record_snippet=raw_snippet,
            is_fatal=defect.is_fatal,
            quarantined_at=datetime.now(timezone.utc).isoformat(),
        )

        self._records.append(q_rec)
        self._counts_by_code[defect.error_code] = self._counts_by_code.get(defect.error_code, 0) + 1
        cat_key = defect.category.value
        self._counts_by_category[cat_key] = self._counts_by_category.get(cat_key, 0) + 1

        return q_rec

    def export_to_json(self, destination_path: Path) -> Path:
        """Write all collected quarantined records to a structured JSON file."""
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        data = [r.model_dump() for r in self._records]
        with open(destination_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return destination_path
