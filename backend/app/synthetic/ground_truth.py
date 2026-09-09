"""Ground truth management and isolation protocols.

CRITICAL PRINCIPLE:
GROUND TRUTH != MODEL INPUT.

Ground truth exists exclusively for scientific evaluation, synthetic scenario validation,
and benchmarking. It must NEVER be exposed as a feature to downstream machine learning
or graph intelligence models.
"""

from typing import List
import pandas as pd

from app.synthetic.schemas import GroundTruthRecord


class GroundTruthManager:
    """Manages ground-truth evaluation metadata with strict isolation guarantees."""

    def __init__(self):
        self._records: List[GroundTruthRecord] = []

    def add_record(self, record: GroundTruthRecord) -> None:
        """Register a ground-truth simulation annotation."""
        self._records.append(record)

    def add_records(self, records: List[GroundTruthRecord]) -> None:
        """Register multiple ground-truth annotations."""
        self._records.extend(records)

    @property
    def records(self) -> List[GroundTruthRecord]:
        """Retrieve stored ground truth records."""
        return list(self._records)

    def to_dataframe(self) -> pd.DataFrame:
        """Convert ground truth records to a pandas DataFrame."""
        if not self._records:
            return pd.DataFrame(
                columns=[
                    "entity_type",
                    "entity_id",
                    "scenario_id",
                    "scenario_category",
                    "behavioral_label",
                    "rationale",
                ]
            )
        data = [r.model_dump() for r in self._records]
        return pd.DataFrame(data)

    def export_csv(self, file_path: str) -> None:
        """Write ground-truth data to an isolated CSV file."""
        df = self.to_dataframe()
        df.to_csv(file_path, index=False)
