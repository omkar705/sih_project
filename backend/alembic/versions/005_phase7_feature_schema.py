"""Phase 7 Behavioral Feature Engine schema.

Revision ID: 005_phase7_feature_schema
Revises: 004_phase6_temporal_schema
Create Date: 2026-09-09 23:30:00.000000

Creates the operational audit and analytical feature tables for Phase 7:
1. behavioral_feature_runs
2. behavioral_feature_records
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "005_phase7_feature_schema"
down_revision: Union[str, None] = "004_phase6_temporal_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Operational audit of feature extraction execution runs
    op.create_table(
        "behavioral_feature_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("feature_set_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("algorithm_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("input_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("total_entities_processed", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_records_generated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("canonical_result_hash", sa.CHAR(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_behavioral_feature_runs_status", "behavioral_feature_runs", ["status"])
    op.create_index("ix_behavioral_feature_runs_started_at", "behavioral_feature_runs", ["started_at"])

    # 2. Evidence-grounded behavioral feature vectors
    op.create_table(
        "behavioral_feature_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "feature_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("behavioral_feature_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("feature_set_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        
        # Typed core metrics for indexed querying & filtering
        sa.Column("activity_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_satoshis", sa.BigInteger(), nullable=True),
        sa.Column("graph_degree", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("temporal_burst_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("motif_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("correlation_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        
        # Complete deterministic feature vector dictionary
        sa.Column("feature_values", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        
        # Type-specific multi-layer provenance references
        sa.Column("supporting_transaction_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_network_observation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_unified_observation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_address_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_correlation_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_temporal_finding_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("supporting_provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        
        sa.Column("deterministic_feature_key", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        
        # Multi-run coexistence guarantee: run-scoped uniqueness
        sa.UniqueConstraint("feature_run_id", "entity_type", "entity_id", name="uq_behavioral_feature_run_entity"),
    )
    op.create_index("ix_behavioral_feature_records_run_id", "behavioral_feature_records", ["feature_run_id"])
    op.create_index("ix_behavioral_feature_records_entity", "behavioral_feature_records", ["entity_type", "entity_id"])
    op.create_index("ix_behavioral_feature_records_key", "behavioral_feature_records", ["deterministic_feature_key"])


def downgrade() -> None:
    op.drop_index("ix_behavioral_feature_records_key", table_name="behavioral_feature_records")
    op.drop_index("ix_behavioral_feature_records_entity", table_name="behavioral_feature_records")
    op.drop_index("ix_behavioral_feature_records_run_id", table_name="behavioral_feature_records")
    op.drop_table("behavioral_feature_records")

    op.drop_index("ix_behavioral_feature_runs_started_at", table_name="behavioral_feature_runs")
    op.drop_index("ix_behavioral_feature_runs_status", table_name="behavioral_feature_runs")
    op.drop_table("behavioral_feature_runs")
