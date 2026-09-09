"""Phase 8 AI/ML Engine schema.

Revision ID: 006_phase8_ml_schema
Revises: 005_phase7_feature_schema
Create Date: 2026-09-10 00:00:00.000000

Creates the operational audit and analytical tables for Phase 8:
1. ml_models
2. ml_training_runs
3. ml_inference_runs
4. ml_anomaly_results
5. ml_explanations
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "006_phase8_ml_schema"
down_revision: Union[str, None] = "005_phase7_feature_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Immutable metadata and configuration for trained ML models
    op.create_table(
        "ml_models",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("model_id", sa.String(length=50), nullable=False),
        sa.Column("model_family", sa.String(length=50), nullable=False, server_default=sa.text("'ISOLATION_FOREST'")),
        sa.Column("model_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("algorithm_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("entity_scope", sa.String(length=20), nullable=False),
        sa.Column("feature_set_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("feature_names", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("hyperparameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("preprocessing_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("training_input_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("training_dataset_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("artifact_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("artifact_path", sa.String(length=255), nullable=False),
        sa.Column("library_versions", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("training_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("model_id", "model_version", name="uq_ml_model_id_version"),
    )
    op.create_index("ix_ml_models_entity_scope", "ml_models", ["entity_scope"])
    op.create_index("ix_ml_models_family", "ml_models", ["model_family"])

    # 2. Operational audit log of model training runs
    op.create_table(
        "ml_training_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "model_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ml_models.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("total_entities_trained", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("training_metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_ml_training_runs_status", "ml_training_runs", ["status"])
    op.create_index("ix_ml_training_runs_started_at", "ml_training_runs", ["started_at"])

    # 3. Operational audit log of batch inference runs
    op.create_table(
        "ml_inference_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "model_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ml_models.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "feature_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("behavioral_feature_runs.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'RUNNING'")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("total_entities_evaluated", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_anomalies_flagged", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("canonical_result_hash", sa.CHAR(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_ml_inference_runs_status", "ml_inference_runs", ["status"])
    op.create_index("ix_ml_inference_runs_model_id", "ml_inference_runs", ["model_id"])
    op.create_index("ix_ml_inference_runs_feature_run_id", "ml_inference_runs", ["feature_run_id"])
    op.create_index("ix_ml_inference_runs_started_at", "ml_inference_runs", ["started_at"])

    # 4. Entity-level analytical anomaly results
    op.create_table(
        "ml_anomaly_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "inference_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ml_inference_runs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "feature_record_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("behavioral_feature_records.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("raw_anomaly_score", sa.Float(), nullable=False),
        sa.Column("normalized_anomaly_score", sa.Float(), nullable=False),
        sa.Column("anomaly_rank", sa.Integer(), nullable=False),
        sa.Column("is_anomaly", sa.Boolean(), nullable=False),
        sa.Column("threshold_used", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=20), nullable=False),
        sa.Column("feature_set_version", sa.String(length=20), nullable=False),
        sa.Column("supporting_provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("deterministic_result_key", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("inference_run_id", "entity_type", "entity_id", name="uq_ml_anomaly_run_entity"),
    )
    op.create_index("ix_ml_anomaly_results_run_id", "ml_anomaly_results", ["inference_run_id"])
    op.create_index("ix_ml_anomaly_results_entity", "ml_anomaly_results", ["entity_type", "entity_id"])
    op.create_index("ix_ml_anomaly_results_rank", "ml_anomaly_results", ["inference_run_id", "anomaly_rank"])
    op.create_index("ix_ml_anomaly_results_flagged", "ml_anomaly_results", ["inference_run_id", "is_anomaly"])
    op.create_index("ix_ml_anomaly_results_key", "ml_anomaly_results", ["deterministic_result_key"])

    # 5. Feature-level post-hoc explanations for flagged entities
    op.create_table(
        "ml_explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "anomaly_result_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ml_anomaly_results.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("entity_type", sa.String(length=20), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("attribution_method", sa.String(length=50), nullable=False, server_default=sa.text("'POST_HOC_MARGINAL_DEVIATION_HEURISTIC'")),
        sa.Column("top_contributing_features", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("explanation_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("anomaly_result_id", name="uq_ml_explanation_anomaly_result"),
    )
    op.create_index("ix_ml_explanations_entity", "ml_explanations", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_index("ix_ml_explanations_entity", table_name="ml_explanations")
    op.drop_table("ml_explanations")

    op.drop_index("ix_ml_anomaly_results_key", table_name="ml_anomaly_results")
    op.drop_index("ix_ml_anomaly_results_flagged", table_name="ml_anomaly_results")
    op.drop_index("ix_ml_anomaly_results_rank", table_name="ml_anomaly_results")
    op.drop_index("ix_ml_anomaly_results_entity", table_name="ml_anomaly_results")
    op.drop_index("ix_ml_anomaly_results_run_id", table_name="ml_anomaly_results")
    op.drop_table("ml_anomaly_results")

    op.drop_index("ix_ml_inference_runs_started_at", table_name="ml_inference_runs")
    op.drop_index("ix_ml_inference_runs_feature_run_id", table_name="ml_inference_runs")
    op.drop_index("ix_ml_inference_runs_model_id", table_name="ml_inference_runs")
    op.drop_index("ix_ml_inference_runs_status", table_name="ml_inference_runs")
    op.drop_table("ml_inference_runs")

    op.drop_index("ix_ml_training_runs_started_at", table_name="ml_training_runs")
    op.drop_index("ix_ml_training_runs_status", table_name="ml_training_runs")
    op.drop_table("ml_training_runs")

    op.drop_index("ix_ml_models_family", table_name="ml_models")
    op.drop_index("ix_ml_models_entity_scope", table_name="ml_models")
    op.drop_table("ml_models")
