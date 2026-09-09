"""Phase 11 Investigation Workspace + Case Intelligence schema.

Revision ID: 008_phase11_case_workspace_schema
Revises: 007_phase9_intelligence_schema
Create Date: 2026-09-10 02:00:00.000000

Creates the persistent workspace and case intelligence tables for Phase 11:
1. investigation_cases
2. case_entity_references
3. case_finding_references
4. case_evidence_references
5. case_notes
6. case_actions
7. case_activity_events
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "008_phase11_case_workspace_schema"
down_revision: Union[str, None] = "007_phase9_intelligence_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Expand alembic_version version_num column so revision identifiers up to 64 chars are supported
    op.execute("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(64)")

    # 1. investigation_cases
    op.create_table(
        "investigation_cases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_number", sa.String(length=50), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default=sa.text("'MEDIUM'")),
        sa.Column("tags", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_by", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("methodology_version", sa.String(length=50), nullable=False, server_default=sa.text("'1.0.0'")),
    )
    op.create_index("ix_investigation_cases_case_number", "investigation_cases", ["case_number"])
    op.create_index("ix_investigation_cases_status", "investigation_cases", ["status"])
    op.create_index("ix_investigation_cases_priority", "investigation_cases", ["priority"])
    op.create_index("ix_investigation_cases_created_at", "investigation_cases", ["created_at"])
    op.create_index("ix_investigation_cases_updated_at", "investigation_cases", ["updated_at"])
    op.create_index("ix_investigation_cases_status_updated", "investigation_cases", ["status", "updated_at"])

    # 2. case_entity_references
    op.create_table(
        "case_entity_references",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("reference_role", sa.String(length=50), nullable=False, server_default=sa.text("'SUPPORTING'")),
        sa.Column("investigator_note", sa.Text(), nullable=True),
        sa.Column("added_by", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("case_id", "entity_type", "entity_id", name="uq_case_entity_ref"),
    )
    op.create_index("ix_case_entity_references_case_id", "case_entity_references", ["case_id"])
    op.create_index("ix_case_entity_references_entity_type", "case_entity_references", ["entity_type"])
    op.create_index("ix_case_entity_references_entity_id", "case_entity_references", ["entity_id"])
    op.create_index("ix_case_entity_lookup", "case_entity_references", ["entity_type", "entity_id"])

    # 3. case_finding_references
    op.create_table(
        "case_finding_references",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("finding_type", sa.String(length=50), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("investigative_priority", sa.Float(), nullable=True),
        sa.Column("confidence_band", sa.String(length=30), nullable=True),
        sa.Column("methodology_version", sa.String(length=50), nullable=False, server_default=sa.text("'1.0.0'")),
        sa.Column("source_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("finding_summary", sa.Text(), nullable=False),
        sa.Column("evidence_references", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("added_by", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.UniqueConstraint("case_id", "finding_type", "source_id", name="uq_case_finding_ref"),
    )
    op.create_index("ix_case_finding_references_case_id", "case_finding_references", ["case_id"])
    op.create_index("ix_case_finding_references_finding_type", "case_finding_references", ["finding_type"])
    op.create_index("ix_case_finding_entity", "case_finding_references", ["entity_type", "entity_id"])

    # 4. case_evidence_references
    op.create_table(
        "case_evidence_references",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evidence_class", sa.String(length=50), nullable=False),
        sa.Column("evidence_source", sa.String(length=50), nullable=False),
        sa.Column("source_record_id", sa.String(length=128), nullable=False),
        sa.Column("evidence_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("provenance_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("added_by", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("added_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_case_evidence_references_case_id", "case_evidence_references", ["case_id"])
    op.create_index("ix_case_evidence_source", "case_evidence_references", ["evidence_source", "source_record_id"])

    # 5. case_notes
    op.create_table(
        "case_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("note_type", sa.String(length=50), nullable=False, server_default=sa.text("'OBSERVATION'")),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("linked_entity_type", sa.String(length=50), nullable=True),
        sa.Column("linked_entity_id", sa.String(length=128), nullable=True),
        sa.Column("linked_finding_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_case_notes_case_id", "case_notes", ["case_id"])
    op.create_index("ix_case_notes_note_type", "case_notes", ["note_type"])

    # 6. case_actions
    op.create_table(
        "case_actions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default=sa.text("'TODO'")),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default=sa.text("'MEDIUM'")),
        sa.Column("assigned_to", sa.String(length=100), nullable=True),
        sa.Column("linked_entity_type", sa.String(length=50), nullable=True),
        sa.Column("linked_entity_id", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_case_actions_case_id", "case_actions", ["case_id"])
    op.create_index("ix_case_actions_status", "case_actions", ["status"])

    # 7. case_activity_events
    op.create_table(
        "case_activity_events",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("case_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("investigation_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("actor", sa.String(length=100), nullable=False, server_default=sa.text("'investigator'")),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("event_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
    )
    op.create_index("ix_case_activity_events_case_id", "case_activity_events", ["case_id"])
    op.create_index("ix_case_activity_events_event_type", "case_activity_events", ["event_type"])
    op.create_index("ix_case_activity_chronological", "case_activity_events", ["case_id", "created_at"])


def downgrade() -> None:
    op.drop_table("case_activity_events")
    op.drop_table("case_actions")
    op.drop_table("case_notes")
    op.drop_table("case_evidence_references")
    op.drop_table("case_finding_references")
    op.drop_table("case_entity_references")
    op.drop_table("investigation_cases")
