"""Phase 5 Evidence Graph Projection schema.

Revision ID: 003_phase5_graph_schema
Revises: 002_phase4_correlation_schema
Create Date: 2026-09-09 22:00:00.000000

Creates the operational audit table for Phase 5:
1. graph_runs
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "003_phase5_graph_schema"
down_revision: Union[str, None] = "002_phase4_correlation_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "graph_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("graph_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("total_nodes", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_edges", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("ip_nodes_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("transaction_nodes_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("address_nodes_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("observed_edges_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("derived_edges_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("canonical_graph_hash", sa.CHAR(length=64), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("validation_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True, server_default=sa.text("'{}'::jsonb")),
        sa.Column("graph_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_graph_runs_status", "graph_runs", ["status"])
    op.create_index("ix_graph_runs_started_at", "graph_runs", ["started_at"])


def downgrade() -> None:
    op.drop_index("ix_graph_runs_started_at", table_name="graph_runs")
    op.drop_index("ix_graph_runs_status", table_name="graph_runs")
    op.drop_table("graph_runs")
