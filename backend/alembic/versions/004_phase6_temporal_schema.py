"""Phase 6 Temporal Intelligence Engine schema.

Revision ID: 004_phase6_temporal_schema
Revises: 003_phase5_graph_schema
Create Date: 2026-09-09 23:00:00.000000

Creates the operational audit and analytical finding tables for Phase 6:
1. temporal_analysis_runs
2. temporal_findings
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "004_phase6_temporal_schema"
down_revision: Union[str, None] = "003_phase5_graph_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Operational audit of temporal analysis execution runs
    op.create_table(
        "temporal_analysis_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("analysis_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("input_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=True, server_default=sa.text("'{}'::jsonb")),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("findings_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("canonical_result_hash", sa.CHAR(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_temporal_analysis_runs_status", "temporal_analysis_runs", ["status"])
    op.create_index("ix_temporal_analysis_runs_started_at", "temporal_analysis_runs", ["started_at"])

    # 2. Evidence-grounded temporal analytical findings
    op.create_table(
        "temporal_findings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "analysis_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("temporal_analysis_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("finding_type", sa.String(length=50), nullable=False),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_count", sa.Integer(), nullable=False),
        sa.Column("elapsed_seconds", sa.Float(), nullable=False),
        sa.Column("value_satoshis", sa.BigInteger(), nullable=True),
        sa.Column("supporting_transaction_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_network_observation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_unified_observation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_correlation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("evidence_class", sa.String(length=20), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("deterministic_finding_key", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("analysis_run_id", "deterministic_finding_key", name="uq_temporal_findings_run_key"),
    )
    op.create_index("ix_temporal_findings_run_id", "temporal_findings", ["analysis_run_id"])
    op.create_index("ix_temporal_findings_type", "temporal_findings", ["finding_type"])
    op.create_index("ix_temporal_findings_entity", "temporal_findings", ["entity_type", "entity_id"])
    op.create_index("ix_temporal_findings_window", "temporal_findings", ["window_start", "window_end"])
    op.create_index("ix_temporal_findings_finding_key", "temporal_findings", ["deterministic_finding_key"])


def downgrade() -> None:
    op.drop_index("ix_temporal_findings_finding_key", table_name="temporal_findings")
    op.drop_index("ix_temporal_findings_window", table_name="temporal_findings")
    op.drop_index("ix_temporal_findings_entity", table_name="temporal_findings")
    op.drop_index("ix_temporal_findings_type", table_name="temporal_findings")
    op.drop_index("ix_temporal_findings_run_id", table_name="temporal_findings")
    op.drop_table("temporal_findings")

    op.drop_index("ix_temporal_analysis_runs_started_at", table_name="temporal_analysis_runs")
    op.drop_index("ix_temporal_analysis_runs_status", table_name="temporal_analysis_runs")
    op.drop_table("temporal_analysis_runs")
