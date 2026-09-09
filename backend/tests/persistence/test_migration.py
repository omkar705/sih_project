"""Tests validating Alembic migration reversibility and determinism.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import os
from pathlib import Path
from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect

from tests.persistence.test_schema import EXPECTED_12_TABLES


@pytest.fixture
def alembic_cfg():
    """Build Alembic configuration referencing backend/alembic.ini."""
    ini_path = Path(__file__).resolve().parents[2] / "alembic.ini"
    cfg = Config(str(ini_path))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[2] / "alembic"))
    return cfg


def test_alembic_migration_reversibility_cycle(engine, alembic_cfg):
    """Verify upgrade head -> downgrade base -> upgrade head executes cleanly and idempotently."""
    # 1. Upgrade to head
    command.upgrade(alembic_cfg, "head")

    inspector = inspect(engine)
    tables_after_upgrade = set(inspector.get_table_names(schema="public"))
    for t in EXPECTED_12_TABLES:
        assert t in tables_after_upgrade, f"Table {t} missing after upgrade head"

    # 2. Downgrade to base
    command.downgrade(alembic_cfg, "base")

    inspector = inspect(engine)
    tables_after_downgrade = set(inspector.get_table_names(schema="public"))
    for t in EXPECTED_12_TABLES:
        assert t not in tables_after_downgrade, f"Table {t} was NOT dropped during downgrade base"

    # 3. Re-upgrade to head
    command.upgrade(alembic_cfg, "head")

    inspector = inspect(engine)
    tables_after_reupgrade = set(inspector.get_table_names(schema="public"))
    for t in EXPECTED_12_TABLES:
        assert t in tables_after_reupgrade, f"Table {t} missing after re-upgrade head"
