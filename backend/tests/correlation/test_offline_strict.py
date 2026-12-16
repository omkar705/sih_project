"""Tests verifying strict offline execution, isolation, and absence of ground-truth simulation labels.

Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Strict Offline Execution: Zero egress to external network hosts.
2. Scientific Isolation: Zero ground-truth simulation labels (scenario_id,
   behavioral_label, rationale) in Phase 4 models or tables.
3. Container Isolation: Correlation services operate strictly within isolated project containers and databases.
"""

from inspect import getmembers
import pytest

from app.core.config import get_settings
from app.correlation.rules import (
    CorrelationRunStatus,
    CorrelationType,
    EvidenceClass,
    RelationshipSemantics,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
)


def test_offline_mode_configuration_strict():
    """Verify system settings enforce strict offline mode."""
    settings = get_settings()
    assert settings.OFFLINE_MODE_STRICT is True


def test_no_ground_truth_labels_in_models():
    """Verify that Phase 4 models contain zero ground-truth simulation columns or attributes."""
    forbidden_attributes = {
        "scenario_id",
        "behavioral_label",
        "rationale",
        "ground_truth",
        "attack_type",
        "confidence_score",
        "risk_score",
    }

    correlation_models = [
        CorrelationRunModel,
        EvidenceCorrelationModel,
        CorrelationEvidenceLinkModel,
    ]

    for model in correlation_models:
        column_names = {c.name for c in model.__table__.columns}
        for forbidden in forbidden_attributes:
            assert forbidden not in column_names, (
                f"Model {model.__name__} violates scientific isolation by containing forbidden column '{forbidden}'"
            )


def test_no_phase5_or_analytical_attributes_in_rules():
    """Verify that rules and controlled vocabulary contain NO Phase 5+ components."""
    forbidden_tokens = [
        "networkx",
        "graph",
        "clustering",
        "machine_learning",
        "anomaly",
        "scoring",
        "confidence",
        "motif",
        "cytoscape",
    ]

    for item in list(CorrelationType) + list(EvidenceClass) + list(RelationshipSemantics):
        val = item.value.lower()
        for token in forbidden_tokens:
            assert token not in val, f"Controlled vocabulary item {val} leaks Phase 5+ concept '{token}'"


def test_all_3_phase4_tables_exist_in_database(engine):
    """Verify all 3 Phase 4 correlation tables exist in public PostgreSQL schema."""
    from sqlalchemy import inspect
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names(schema="public"))
    expected_tables = [
        "correlation_runs",
        "evidence_correlations",
        "correlation_evidence_links",
    ]
    for t in expected_tables:
        assert t in existing_tables, f"Phase 4 table '{t}' is missing from PostgreSQL schema"

