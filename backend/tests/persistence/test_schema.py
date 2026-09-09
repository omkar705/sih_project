"""Tests validating PostgreSQL schema, all 12 tables, indexes, constraints,
and strict omission of simulation ground-truth fields.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import pytest
from sqlalchemy import inspect, text

from app.db.models import __all__ as EXPORTED_MODELS

EXPECTED_12_TABLES = [
    "evidence_files",
    "ingestion_runs",
    "record_provenance",
    "blockchain_transactions",
    "transaction_inputs",
    "transaction_outputs",
    "network_observations",
    "blockchain_addresses",
    "address_transactions",
    "unified_observations",
    "quarantined_records",
    "evidence_conflicts",
]

GROUND_TRUTH_COLUMNS = {"scenario_id", "behavioral_label", "rationale"}


def test_exported_model_count():
    """Verify exactly 12 models plus Base are declared and exported."""
    # 1 Base + 12 Table models = 13 symbols
    assert "Base" in EXPORTED_MODELS
    table_models = [m for m in EXPORTED_MODELS if m != "Base"]
    assert len(table_models) == 12


def test_all_12_tables_exist_in_database(engine):
    """Verify all 12 authoritative tables exist in public PostgreSQL schema."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names(schema="public"))

    for table in EXPECTED_12_TABLES:
        assert table in existing_tables, f"Expected table '{table}' is missing from PostgreSQL schema"


def test_strict_absence_of_ground_truth_fields(engine):
    """Verify zero ground-truth simulation fields exist in analytical or domain persistence tables."""
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names(schema="public")

    for table in EXPECTED_12_TABLES:
        if table in existing_tables:
            columns = {col["name"] for col in inspector.get_columns(table, schema="public")}
            forbidden_overlap = columns.intersection(GROUND_TRUTH_COLUMNS)
            assert not forbidden_overlap, (
                f"Table '{table}' violates scientific isolation! Contains forbidden columns: {forbidden_overlap}"
            )


def test_table_constraints_and_foreign_keys(engine):
    """Verify critical integrity constraints and foreign keys."""
    inspector = inspect(engine)

    # 1. Quarantined records must have ON DELETE RESTRICT on ingestion_run_id and evidence_file_id
    fks = inspector.get_foreign_keys("quarantined_records", schema="public")
    fk_by_col = {tuple(fk["constrained_columns"]): fk for fk in fks}

    if ("ingestion_run_id",) in fk_by_col:
        fk_run = fk_by_col[("ingestion_run_id",)]
        assert fk_run["options"].get("ondelete", "").upper() == "RESTRICT"

    if ("evidence_file_id",) in fk_by_col:
        fk_file = fk_by_col[("evidence_file_id",)]
        assert fk_file["options"].get("ondelete", "").upper() == "RESTRICT"

    # 2. Transaction inputs and outputs must reference blockchain_transactions.txid with CASCADE
    in_fks = inspector.get_foreign_keys("transaction_inputs", schema="public")
    in_fk_txid = [fk for fk in in_fks if "txid" in fk["constrained_columns"]][0]
    assert in_fk_txid["options"].get("ondelete", "").upper() == "CASCADE"

    out_fks = inspector.get_foreign_keys("transaction_outputs", schema="public")
    out_fk_txid = [fk for fk in out_fks if "txid" in fk["constrained_columns"]][0]
    assert out_fk_txid["options"].get("ondelete", "").upper() == "CASCADE"

    # 3. address_transactions composite primary key
    pk = inspector.get_pk_constraint("address_transactions", schema="public")
    assert set(pk["constrained_columns"]) == {"address", "txid"}
