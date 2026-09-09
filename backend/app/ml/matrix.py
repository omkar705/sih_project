"""Feature matrix construction and dual-domain representation for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Deterministic Ordering:
   - Column order is strictly defined by alphabetical sorting of approved FeatureRegistry names.
   - Row order is strictly defined by sorting entity_id ASC.
2. Dual-Domain Retention:
   - Builds numerical float64 matrix for model operations while retaining raw Phase 7 feature
     dictionaries in memory so explanations can be reported in original empirical units.
3. Strict Scope Separation:
   - Features from different entity types are never blended into a unified sparse matrix.
4. Satoshi Precision:
   - Satoshi integer values are converted to float64 for numerical matrix construction,
     while original integers remain preserved in the raw feature store.
"""

from dataclasses import dataclass
import hashlib
from typing import Any
import uuid

import numpy as np

from app.feature.definitions import FeatureRegistry
from app.feature.models import FeatureEntityType
from app.ml.canonical import canonical_json_dump, canonicalize_value
from app.ml.models import MLEntityScope


@dataclass
class DualDomainFeatureMatrix:
    """Container holding both the numerical ML matrix and the raw empirical feature store."""
    entity_scope: MLEntityScope
    feature_names: list[str]
    entity_ids: list[str]
    record_ids: list[uuid.UUID]
    matrix: np.ndarray  # shape (N, D), dtype float64, np.nan for missing
    raw_feature_store: list[dict[str, Any]]
    provenance_map: dict[str, list[int]]
    matrix_hash: str


class FeatureMatrixBuilder:
    """Builds deterministic dual-domain feature matrices from Phase 7 feature records."""

    @staticmethod
    def get_ordered_feature_names(entity_scope: MLEntityScope) -> list[str]:
        """Return approved feature names for entity scope sorted alphabetically."""
        f_scope = FeatureEntityType(entity_scope.value)
        defs = FeatureRegistry.get_definitions(f_scope)
        return sorted(f.name for f in defs)

    @classmethod
    def build_matrix(
        cls,
        records: list[Any],
        entity_scope: MLEntityScope,
    ) -> DualDomainFeatureMatrix:
        """Construct deterministic feature matrix and retain raw empirical feature store.

        Args:
            records: List of BehavioralFeatureRecordModel or equivalent objects.
            entity_scope: Target entity scope (IP, TRANSACTION, ADDRESS).

        Returns:
            DualDomainFeatureMatrix containing numerical matrix and empirical raw store.
        """
        feature_names = cls.get_ordered_feature_names(entity_scope)
        n_features = len(feature_names)

        # 1. Filter by entity scope and sort deterministically by entity_id
        matching_records = [
            r for r in records if getattr(r, "entity_type", "") == entity_scope.value
        ]
        sorted_records = sorted(
            matching_records, key=lambda r: str(getattr(r, "entity_id", "")).strip()
        )

        n_entities = len(sorted_records)
        matrix = np.full((n_entities, n_features), np.nan, dtype=np.float64)

        entity_ids: list[str] = []
        record_ids: list[uuid.UUID] = []
        raw_feature_store: list[dict[str, Any]] = []
        provenance_map: dict[str, list[int]] = {}

        # 2. Extract features deterministically
        for row_idx, rec in enumerate(sorted_records):
            eid = str(getattr(rec, "entity_id", "")).strip()
            rid = getattr(rec, "id", None)
            f_vals = getattr(rec, "feature_values", {}) or {}
            prov_ids = getattr(rec, "supporting_provenance_ids", []) or []

            entity_ids.append(eid)
            record_ids.append(rid)
            raw_feature_store.append(dict(f_vals))
            provenance_map[eid] = sorted(int(p) for p in prov_ids if p is not None)

            for col_idx, fname in enumerate(feature_names):
                val = f_vals.get(fname)
                if val is not None:
                    try:
                        matrix[row_idx, col_idx] = float(val)
                    except (ValueError, TypeError):
                        matrix[row_idx, col_idx] = np.nan

        # 3. Compute deterministic matrix hash
        matrix_hash = cls.compute_matrix_hash(entity_ids, feature_names, matrix)

        return DualDomainFeatureMatrix(
            entity_scope=entity_scope,
            feature_names=feature_names,
            entity_ids=entity_ids,
            record_ids=record_ids,
            matrix=matrix,
            raw_feature_store=raw_feature_store,
            provenance_map=provenance_map,
            matrix_hash=matrix_hash,
        )

    @staticmethod
    def compute_matrix_hash(
        entity_ids: list[str], feature_names: list[str], matrix: np.ndarray
    ) -> str:
        """Compute SHA-256 hash over canonical representation of the matrix."""
        canonical_rows = []
        for i, eid in enumerate(entity_ids):
            row_vals = [
                canonicalize_value(float(matrix[i, j])) if not np.isnan(matrix[i, j]) else None
                for j in range(len(feature_names))
            ]
            canonical_rows.append({"entity_id": eid, "values": row_vals})

        doc = {
            "entity_ids": sorted(entity_ids),
            "feature_names": sorted(feature_names),
            "rows": canonical_rows,
        }
        raw_json = canonical_json_dump(doc)
        return hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
