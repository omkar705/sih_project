"""Phase 4 Cross-Layer Correlation schema.

Revision ID: 002_phase4_correlation_schema
Revises: 001_phase3_schema
Create Date: 2026-09-09 21:00:00.000000

Creates the 3 correlation tables for Phase 4:
1. correlation_runs
2. evidence_correlations
3. correlation_evidence_links
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "002_phase4_correlation_schema"
down_revision: Union[str, None] = "001_phase3_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. correlation_runs
    op.create_table(
        "correlation_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("candidates_evaluated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("correlations_created", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("correlations_duplicate", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("run_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_correlation_runs_status", "correlation_runs", ["status"])
    op.create_index("ix_correlation_runs_started_at", "correlation_runs", ["started_at"])

    # 2. evidence_correlations
    op.create_table(
        "evidence_correlations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("correlation_type", sa.String(length=50), nullable=False),
        sa.Column("evidence_class", sa.String(length=20), nullable=False),
        sa.Column("source_entity_type", sa.String(length=50), nullable=False),
        sa.Column("source_entity_id", sa.String(length=100), nullable=False),
        sa.Column("target_entity_type", sa.String(length=50), nullable=False),
        sa.Column("target_entity_id", sa.String(length=100), nullable=False),
        sa.Column("intermediate_entity_type", sa.String(length=50), nullable=True),
        sa.Column("intermediate_entity_id", sa.String(length=100), nullable=True),
        sa.Column("relationship_semantics", sa.String(length=100), nullable=False),
        sa.Column("correlation_rule_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("correlation_key", sa.CHAR(length=64), nullable=False),
        sa.Column("correlation_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["correlation_run_id"], ["correlation_runs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("correlation_id", name="uq_evidence_correlations_correlation_id"),
        sa.UniqueConstraint("correlation_key", name="uq_evidence_correlations_key"),
    )
    op.create_index("ix_evidence_correlations_correlation_id", "evidence_correlations", ["correlation_id"])
    op.create_index("ix_evidence_correlations_type", "evidence_correlations", ["correlation_type"])
    op.create_index("ix_evidence_correlations_key", "evidence_correlations", ["correlation_key"])
    op.create_index("ix_evidence_correlations_run_id", "evidence_correlations", ["correlation_run_id"])
    op.create_index("ix_evidence_correlations_source", "evidence_correlations", ["source_entity_type", "source_entity_id"])
    op.create_index("ix_evidence_correlations_target", "evidence_correlations", ["target_entity_type", "target_entity_id"])

    # 3. correlation_evidence_links
    op.create_table(
        "correlation_evidence_links",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("correlation_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("record_provenance_id", sa.BigInteger(), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["correlation_id"], ["evidence_correlations.correlation_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["record_provenance_id"], ["record_provenance.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("correlation_id", "record_provenance_id", "role", name="uq_correlation_evidence_link"),
    )
    op.create_index("ix_correlation_evidence_links_correlation_id", "correlation_evidence_links", ["correlation_id"])
    op.create_index("ix_correlation_evidence_links_record_provenance_id", "correlation_evidence_links", ["record_provenance_id"])


def downgrade() -> None:
    op.drop_index("ix_correlation_evidence_links_record_provenance_id", table_name="correlation_evidence_links")
    op.drop_index("ix_correlation_evidence_links_correlation_id", table_name="correlation_evidence_links")
    op.drop_table("correlation_evidence_links")

    op.drop_index("ix_evidence_correlations_target", table_name="evidence_correlations")
    op.drop_index("ix_evidence_correlations_source", table_name="evidence_correlations")
    op.drop_index("ix_evidence_correlations_run_id", table_name="evidence_correlations")
    op.drop_index("ix_evidence_correlations_key", table_name="evidence_correlations")
    op.drop_index("ix_evidence_correlations_type", table_name="evidence_correlations")
    op.drop_index("ix_evidence_correlations_correlation_id", table_name="evidence_correlations")
    op.drop_table("evidence_correlations")

    op.drop_index("ix_correlation_runs_started_at", table_name="correlation_runs")
    op.drop_index("ix_correlation_runs_status", table_name="correlation_runs")
    op.drop_table("correlation_runs")
