"""Phase 3 authoritative PostgreSQL persistence schema.

Revision ID: 001_phase3_schema
Revises: None
Create Date: 2026-09-09 20:00:00.000000

Creates the 12 authoritative persistence tables for Phase 3:
1. evidence_files
2. ingestion_runs
3. record_provenance
4. blockchain_transactions
5. transaction_inputs
6. transaction_outputs
7. network_observations
8. blockchain_addresses
9. address_transactions
10. unified_observations
11. quarantined_records
12. evidence_conflicts
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers, used by Alembic.
revision: str = "001_phase3_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. evidence_files
    op.create_table(
        "evidence_files",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("sha256_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("format", sa.String(length=20), nullable=False),
        sa.Column("first_ingested_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("file_size_bytes >= 0", name="ck_evidence_files_size"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sha256_hash", name="uq_evidence_files_hash"),
    )
    op.create_index("ix_evidence_files_sha256", "evidence_files", ["sha256_hash"])

    # 2. ingestion_runs
    op.create_table(
        "ingestion_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_file_id", sa.BigInteger(), nullable=False),
        sa.Column("detected_schema", sa.String(length=50), nullable=False),
        sa.Column("schema_version", sa.String(length=20), server_default="1.0.0", nullable=False),
        sa.Column("parser_version", sa.String(length=20), server_default="1.0.0", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_ms", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("total_records", sa.Integer(), nullable=False),
        sa.Column("valid_records", sa.Integer(), nullable=False),
        sa.Column("quarantined_records", sa.Integer(), nullable=False),
        sa.Column("duplicate_records", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("canonical_dataset_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("validation_summary", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.CheckConstraint("duration_ms >= 0.0", name="ck_ingestion_runs_duration"),
        sa.CheckConstraint("total_records >= 0", name="ck_ingestion_runs_total"),
        sa.CheckConstraint("valid_records >= 0", name="ck_ingestion_runs_valid"),
        sa.CheckConstraint("quarantined_records >= 0", name="ck_ingestion_runs_quarantined"),
        sa.CheckConstraint("duplicate_records >= 0", name="ck_ingestion_runs_duplicate"),
        sa.ForeignKeyConstraint(["evidence_file_id"], ["evidence_files.id"], ondelete="RESTRICT", name="fk_ingestion_runs_evidence_file"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingestion_runs_evidence_file_id", "ingestion_runs", ["evidence_file_id"])

    # 3. record_provenance
    op.create_table(
        "record_provenance",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("evidence_file_id", sa.BigInteger(), nullable=False),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_record_index", sa.Integer(), nullable=False),
        sa.Column("source_record_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("canonical_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("source_record_index >= 1", name="ck_provenance_record_index"),
        sa.ForeignKeyConstraint(["evidence_file_id"], ["evidence_files.id"], ondelete="RESTRICT", name="fk_record_provenance_evidence_file"),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], ondelete="RESTRICT", name="fk_record_provenance_ingestion_run"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ingestion_run_id", "source_record_index", "entity_type", "entity_id", name="uq_record_provenance"),
    )
    op.create_index("ix_record_provenance_entity", "record_provenance", ["entity_type", "entity_id"])
    op.create_index("ix_record_provenance_run_id", "record_provenance", ["ingestion_run_id"])
    op.create_index("ix_record_provenance_evidence_file_id", "record_provenance", ["evidence_file_id"])

    # 4. blockchain_transactions
    op.create_table(
        "blockchain_transactions",
        sa.Column("txid", sa.CHAR(length=64), nullable=False),
        sa.Column("canonical_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("block_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fee_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("fee_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("total_input_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("total_input_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("total_output_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("total_output_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("input_count", sa.Integer(), nullable=False),
        sa.Column("output_count", sa.Integer(), nullable=False),
        sa.Column("dominant_script_type", sa.String(length=20), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("fee_satoshis >= 0", name="ck_tx_fee_satoshis"),
        sa.CheckConstraint("fee_btc >= 0.0", name="ck_tx_fee_btc"),
        sa.CheckConstraint("total_input_satoshis >= 0", name="ck_tx_total_input_satoshis"),
        sa.CheckConstraint("total_input_btc >= 0.0", name="ck_tx_total_input_btc"),
        sa.CheckConstraint("total_output_satoshis >= 0", name="ck_tx_total_output_satoshis"),
        sa.CheckConstraint("total_output_btc >= 0.0", name="ck_tx_total_output_btc"),
        sa.CheckConstraint("input_count >= 1", name="ck_tx_input_count"),
        sa.CheckConstraint("output_count >= 1", name="ck_tx_output_count"),
        sa.PrimaryKeyConstraint("txid"),
    )
    op.create_index("ix_blockchain_transactions_timestamp", "blockchain_transactions", ["block_timestamp"])

    # 5. transaction_inputs
    op.create_table(
        "transaction_inputs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("txid", sa.CHAR(length=64), nullable=False),
        sa.Column("input_index", sa.Integer(), nullable=False),
        sa.Column("address", sa.String(length=100), nullable=False),
        sa.Column("amount_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("amount_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("prev_txid", sa.CHAR(length=64), nullable=True),
        sa.Column("prev_output_index", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("input_index >= 0", name="ck_tx_input_index"),
        sa.CheckConstraint("amount_satoshis >= 0", name="ck_tx_input_satoshis"),
        sa.CheckConstraint("amount_btc >= 0.0", name="ck_tx_input_btc"),
        sa.CheckConstraint("prev_output_index >= 0", name="ck_tx_input_prev_index"),
        sa.ForeignKeyConstraint(["txid"], ["blockchain_transactions.txid"], ondelete="CASCADE", name="fk_tx_inputs_txid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("txid", "input_index", name="uq_tx_input"),
    )
    op.create_index("ix_transaction_inputs_txid", "transaction_inputs", ["txid"])
    op.create_index("ix_transaction_inputs_address", "transaction_inputs", ["address"])

    # 6. transaction_outputs
    op.create_table(
        "transaction_outputs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("txid", sa.CHAR(length=64), nullable=False),
        sa.Column("output_index", sa.Integer(), nullable=False),
        sa.Column("address", sa.String(length=100), nullable=False),
        sa.Column("amount_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("amount_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("script_type", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("output_index >= 0", name="ck_tx_output_index"),
        sa.CheckConstraint("amount_satoshis >= 0", name="ck_tx_output_satoshis"),
        sa.CheckConstraint("amount_btc >= 0.0", name="ck_tx_output_btc"),
        sa.ForeignKeyConstraint(["txid"], ["blockchain_transactions.txid"], ondelete="CASCADE", name="fk_tx_outputs_txid"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("txid", "output_index", name="uq_tx_output"),
    )
    op.create_index("ix_transaction_outputs_txid", "transaction_outputs", ["txid"])
    op.create_index("ix_transaction_outputs_address", "transaction_outputs", ["address"])

    # 7. network_observations
    op.create_table(
        "network_observations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("observation_fingerprint", sa.CHAR(length=64), nullable=False),
        sa.Column("source_observation_id", sa.String(length=100), nullable=True),
        sa.Column("observation_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("src_ip", postgresql.INET(), nullable=False),
        sa.Column("dst_ip", postgresql.INET(), nullable=False),
        sa.Column("src_port", sa.Integer(), nullable=False),
        sa.Column("dst_port", sa.Integer(), nullable=False),
        sa.Column("txid", sa.CHAR(length=64), nullable=True),
        sa.Column("geo_country", sa.CHAR(length=2), nullable=False),
        sa.Column("asn", sa.BigInteger(), nullable=False),
        sa.Column("packet_size_bytes", sa.Integer(), nullable=False),
        sa.Column("relay_protocol", sa.String(length=30), server_default="bitcoin-p2p", nullable=False),
        sa.Column("canonical_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("src_port BETWEEN 1 AND 65535", name="ck_net_src_port"),
        sa.CheckConstraint("dst_port BETWEEN 1 AND 65535", name="ck_net_dst_port"),
        sa.CheckConstraint("asn > 0", name="ck_net_asn"),
        sa.CheckConstraint("packet_size_bytes >= 0 AND packet_size_bytes <= 65535", name="ck_net_packet_size"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("observation_fingerprint", name="uq_network_observations_fingerprint"),
    )
    op.create_index("ix_network_observations_timestamp", "network_observations", ["observation_timestamp"])
    op.create_index("ix_network_observations_src_ip", "network_observations", ["src_ip"])
    op.create_index("ix_network_observations_dst_ip", "network_observations", ["dst_ip"])
    op.create_index("ix_network_observations_txid", "network_observations", ["txid"])

    # 8. blockchain_addresses
    op.create_table(
        "blockchain_addresses",
        sa.Column("address", sa.String(length=100), nullable=False),
        sa.Column("address_type", sa.String(length=20), nullable=False),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False),
        sa.Column("tx_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("tx_count >= 1", name="ck_address_tx_count"),
        sa.PrimaryKeyConstraint("address"),
    )
    op.create_index("ix_blockchain_addresses_first_seen", "blockchain_addresses", ["first_seen"])
    op.create_index("ix_blockchain_addresses_last_seen", "blockchain_addresses", ["last_seen"])

    # 9. address_transactions
    op.create_table(
        "address_transactions",
        sa.Column("address", sa.String(length=100), nullable=False),
        sa.Column("txid", sa.CHAR(length=64), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["address"], ["blockchain_addresses.address"], ondelete="CASCADE", name="fk_addr_tx_address"),
        sa.ForeignKeyConstraint(["txid"], ["blockchain_transactions.txid"], ondelete="CASCADE", name="fk_addr_tx_txid"),
        sa.PrimaryKeyConstraint("address", "txid"),
    )
    op.create_index("ix_address_transactions_txid", "address_transactions", ["txid"])

    # 10. unified_observations
    op.create_table(
        "unified_observations",
        sa.Column("observation_id", sa.String(length=100), nullable=False),
        sa.Column("canonical_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("observation_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("src_ip", postgresql.INET(), nullable=False),
        sa.Column("dst_ip", postgresql.INET(), nullable=False),
        sa.Column("src_port", sa.Integer(), nullable=False),
        sa.Column("dst_port", sa.Integer(), nullable=False),
        sa.Column("txid", sa.CHAR(length=64), nullable=True),
        sa.Column("input_addresses", postgresql.ARRAY(sa.String()), server_default=sa.text("'{}'::text[]"), nullable=False),
        sa.Column("output_addresses", postgresql.ARRAY(sa.String()), server_default=sa.text("'{}'::text[]"), nullable=False),
        sa.Column("amounts_satoshis", postgresql.ARRAY(sa.BigInteger()), server_default=sa.text("'{}'::bigint[]"), nullable=False),
        sa.Column("total_amount_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("total_amount_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("fee_satoshis", sa.BigInteger(), nullable=False),
        sa.Column("fee_btc", sa.Numeric(precision=16, scale=8), nullable=False),
        sa.Column("script_type", sa.String(length=20), nullable=False),
        sa.Column("geo_country", sa.CHAR(length=2), nullable=False),
        sa.Column("asn", sa.BigInteger(), nullable=False),
        sa.Column("observation_type", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint("src_port BETWEEN 1 AND 65535", name="ck_uni_src_port"),
        sa.CheckConstraint("dst_port BETWEEN 1 AND 65535", name="ck_uni_dst_port"),
        sa.CheckConstraint("asn > 0", name="ck_uni_asn"),
        sa.CheckConstraint("total_amount_satoshis >= 0", name="ck_uni_total_satoshis"),
        sa.CheckConstraint("total_amount_btc >= 0.0", name="ck_uni_total_btc"),
        sa.CheckConstraint("fee_satoshis >= 0", name="ck_uni_fee_satoshis"),
        sa.CheckConstraint("fee_btc >= 0.0", name="ck_uni_fee_btc"),
        sa.PrimaryKeyConstraint("observation_id"),
    )
    op.create_index("ix_unified_observations_timestamp", "unified_observations", ["observation_timestamp"])
    op.create_index("ix_unified_observations_txid", "unified_observations", ["txid"])

    # 11. quarantined_records
    op.create_table(
        "quarantined_records",
        sa.Column("quarantine_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_file_id", sa.BigInteger(), nullable=True),
        sa.Column("ingestion_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_record_index", sa.Integer(), nullable=True),
        sa.Column("source_record_identifier", sa.String(length=100), nullable=True),
        sa.Column("validation_category", sa.String(length=30), nullable=False),
        sa.Column("error_code", sa.String(length=50), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column("field_name", sa.String(length=100), nullable=True),
        sa.Column("raw_record_snippet", sa.String(length=512), nullable=False),
        sa.Column("is_fatal", sa.Boolean(), server_default=sa.text("FALSE"), nullable=False),
        sa.Column("quarantined_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source_record_index >= 1", name="ck_quarantine_record_index"),
        sa.ForeignKeyConstraint(["evidence_file_id"], ["evidence_files.id"], ondelete="RESTRICT", name="fk_quarantine_evidence_file"),
        sa.ForeignKeyConstraint(["ingestion_run_id"], ["ingestion_runs.id"], ondelete="RESTRICT", name="fk_quarantine_ingestion_run"),
        sa.PrimaryKeyConstraint("quarantine_id"),
    )
    op.create_index("ix_quarantined_records_run_id", "quarantined_records", ["ingestion_run_id"])
    op.create_index("ix_quarantined_records_error_code", "quarantined_records", ["error_code"])

    # 12. evidence_conflicts
    op.create_table(
        "evidence_conflicts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("entity_type", sa.String(length=50), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("existing_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("conflicting_content_hash", sa.CHAR(length=64), nullable=False),
        sa.Column("existing_evidence_file_id", sa.BigInteger(), nullable=True),
        sa.Column("conflicting_evidence_file_id", sa.BigInteger(), nullable=True),
        sa.Column("conflicting_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("conflicting_raw_snippet", sa.String(length=512), nullable=False),
        sa.Column("conflict_reason", sa.Text(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["existing_evidence_file_id"], ["evidence_files.id"], ondelete="RESTRICT", name="fk_conflict_existing_file"),
        sa.ForeignKeyConstraint(["conflicting_evidence_file_id"], ["evidence_files.id"], ondelete="RESTRICT", name="fk_conflict_conflicting_file"),
        sa.ForeignKeyConstraint(["conflicting_run_id"], ["ingestion_runs.id"], ondelete="RESTRICT", name="fk_conflict_run"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evidence_conflicts_entity", "evidence_conflicts", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_table("evidence_conflicts")
    op.drop_table("quarantined_records")
    op.drop_table("unified_observations")
    op.drop_table("address_transactions")
    op.drop_table("blockchain_addresses")
    op.drop_table("network_observations")
    op.drop_table("transaction_outputs")
    op.drop_table("transaction_inputs")
    op.drop_table("blockchain_transactions")
    op.drop_table("record_provenance")
    op.drop_table("ingestion_runs")
    op.drop_table("evidence_files")
