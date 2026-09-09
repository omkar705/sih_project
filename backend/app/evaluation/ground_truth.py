"""Isolated ground-truth loader for Phase 12 scientific evaluation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

CRITICAL INVARIANT:
This module is strictly isolated to the evaluation harness.
Operational pipeline modules must NEVER import from this package.
"""

from pathlib import Path
from typing import Dict, List, Optional, Set
import pandas as pd

from app.synthetic.schemas import GroundTruthRecord


class GroundTruthLoader:
    """Loads and queries synthetic ground truth annotations exclusively for evaluation."""

    def __init__(self, records: Optional[List[GroundTruthRecord]] = None):
        self._records: List[GroundTruthRecord] = records or []
        self._by_entity_id: Dict[str, GroundTruthRecord] = {
            r.entity_id: r for r in self._records
        }

    @classmethod
    def from_csv(cls, file_path: str | Path) -> "GroundTruthLoader":
        """Load ground truth from isolated CSV file."""
        p = Path(file_path)
        if not p.exists():
            raise FileNotFoundError(f"Ground truth file not found: {p}")
        df = pd.read_csv(p)
        records = [
            GroundTruthRecord(**row) for row in df.to_dict(orient="records")
        ]
        return cls(records)

    @classmethod
    def from_dataset_dir(cls, dataset_dir: str | Path) -> "GroundTruthLoader":
        """Load ground truth from a dataset directory containing ground_truth.csv."""
        csv_path = Path(dataset_dir) / "ground_truth.csv"
        return cls.from_csv(csv_path)

    @property
    def total_records(self) -> int:
        """Total count of ground truth records."""
        return len(self._records)

    def is_suspicious(self, entity_id: str) -> bool:
        """Check whether an entity is explicitly annotated as suspicious-like."""
        rec = self._by_entity_id.get(entity_id)
        if rec is None:
            return False
        return rec.scenario_category == "suspicious_like"

    def is_benign(self, entity_id: str) -> bool:
        """Check whether an entity is explicitly annotated as benign."""
        rec = self._by_entity_id.get(entity_id)
        if rec is None:
            return False
        return rec.scenario_category == "benign"

    def get_record(self, entity_id: str) -> Optional[GroundTruthRecord]:
        """Retrieve full ground truth record for an entity."""
        return self._by_entity_id.get(entity_id)

    def get_all_suspicious_entities(
        self, entity_type: Optional[str] = None
    ) -> Set[str]:
        """Get set of entity IDs explicitly marked suspicious-like."""
        return {
            r.entity_id
            for r in self._records
            if r.scenario_category == "suspicious_like"
            and (entity_type is None or r.entity_type == entity_type)
        }

    def get_all_benign_entities(
        self, entity_type: Optional[str] = None
    ) -> Set[str]:
        """Get set of entity IDs explicitly marked benign."""
        return {
            r.entity_id
            for r in self._records
            if r.scenario_category == "benign"
            and (entity_type is None or r.entity_type == entity_type)
        }

    def get_suspicious_scenarios(self) -> Set[str]:
        """Get unique scenario IDs categorized as suspicious-like."""
        return {
            r.scenario_id
            for r in self._records
            if r.scenario_category == "suspicious_like"
        }

    def get_entities_by_scenario(self, scenario_id: str) -> Set[str]:
        """Get all entity IDs belonging to a specific scenario."""
        return {r.entity_id for r in self._records if r.scenario_id == scenario_id}
