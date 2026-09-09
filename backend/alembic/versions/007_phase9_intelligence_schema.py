"""Phase 9 Investigative Intelligence Layer schema.

Revision ID: 007_phase9_intelligence_schema
Revises: 006_phase8_ml_schema
Create Date: 2026-09-10 01:00:00.000000

Creates the operational intelligence and explainability tables for Phase 9:
1. investigative_priority_runs
2. investigative_priorities
3. investigative_signals
4. investigative_explanations
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "007_phase9_intelligence_schema"
down_revision: Union[str, None] = "006_phase8_ml_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Operational audit log of investigative intelligence runs
    op.create_table(
        "investigative_priority_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("pipeline_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("input_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("total_entities_evaluated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("priority_band_counts", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("canonical_result_hash", sa.CHAR(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_investigative_priority_runs_status", "investigative_priority_runs", ["status"])
    op.create_index("ix_investigative_priority_runs_started_at", "investigative_priority_runs", ["started_at"])

    # 2. Entity-level investigative priority records
    op.create_table(
        "investigative_priorities",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "priority_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("investigative_priority_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("priority_score", sa.Float(), nullable=False),
        sa.Column("priority_band", sa.String(length=20), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False),
        sa.Column("subsystem_scores", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("active_subsystems_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("independent_evidence_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_signals_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("confidence_band", sa.String(length=20), nullable=False),
        sa.Column("uncertainty_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("suggested_actions", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("deterministic_priority_key", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("priority_run_id", "entity_type", "entity_id", name="uq_investigative_priority_run_entity"),
    )
    op.create_index("ix_investigative_priorities_run_id", "investigative_priorities", ["priority_run_id"])
    op.create_index("ix_investigative_priorities_entity", "investigative_priorities", ["entity_type", "entity_id"])
    op.create_index("ix_investigative_priorities_rank", "investigative_priorities", ["priority_run_id", "priority_rank"])
    op.create_index("ix_investigative_priorities_band", "investigative_priorities", ["priority_run_id", "priority_band"])
    op.create_index("ix_investigative_priorities_key", "investigative_priorities", ["deterministic_priority_key"])

    # 3. Contributing atomic investigative signals
    op.create_table(
        "investigative_signals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "priority_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("investigative_priorities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("source_subsystem", sa.String(length=20), nullable=False),
        sa.Column("signal_type", sa.String(length=50), nullable=False),
        sa.Column("raw_value", sa.Float(), nullable=False),
        sa.Column("raw_unit", sa.String(length=30), nullable=False),
        sa.Column("normalized_intensity", sa.Float(), nullable=False),
        sa.Column("normalization_method", sa.String(length=50), nullable=False),
        sa.Column("evidence_class", sa.String(length=20), nullable=False),
        sa.Column("analytical_description", sa.Text(), nullable=False),
        sa.Column("supporting_evidence_table", sa.String(length=50), nullable=True),
        sa.Column("supporting_evidence_id", sa.String(length=100), nullable=True),
        sa.Column("supporting_provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_investigative_signals_priority_id", "investigative_signals", ["priority_id"])
    op.create_index("ix_investigative_signals_entity", "investigative_signals", ["entity_type", "entity_id"])
    op.create_index("ix_investigative_signals_subsystem", "investigative_signals", ["source_subsystem"])
    op.create_index("ix_investigative_signals_type", "investigative_signals", ["signal_type"])

    # 4. Math-grounded 7-point investigative explanations
    op.create_table(
        "investigative_explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "priority_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("investigative_priorities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("narrative_summary", sa.Text(), nullable=False),
        sa.Column("contributing_subsystems", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("contributing_signals", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("evidence_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("uncertainty_statement", sa.Text(), nullable=False),
        sa.Column("recommended_actions", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("priority_id", name="uq_investigative_explanation_priority"),
    )
    op.create_index("ix_investigative_explanations_entity", "investigative_explanations", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_index("ix_investigative_explanations_entity", table_name="investigative_explanations")
    op.drop_table("investigative_explanations")

    op.drop_index("ix_investigative_signals_type", table_name="investigative_signals")
    op.drop_index("ix_investigative_signals_subsystem", table_name="investigative_signals")
    op.drop_index("ix_investigative_signals_entity", table_name="investigative_signals")
    op.drop_index("ix_investigative_signals_priority_id", table_name="investigative_signals")
    op.drop_table("investigative_signals")

    op.drop_index("ix_investigative_priorities_key", table_name="investigative_priorities")
    op.drop_index("ix_investigative_priorities_band", table_name="investigative_priorities")
    op.drop_index("ix_investigative_priorities_rank", table_name="investigative_priorities")
    op.drop_index("ix_investigative_priorities_entity", table_name="investigative_priorities")
    op.drop_index("ix_investigative_priorities_run_id", table_name="investigative_priorities")
    op.drop_table("investigative_priorities")

    op.drop_index("ix_investigative_priority_runs_started_at", table_name="investigative_priority_runs")
    op.drop_index("ix_investigative_priority_runs_status", table_name="investigative_priority_runs")
    op.drop_table("investigative_priority_runs")
