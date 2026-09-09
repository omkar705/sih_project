"""SQLAlchemy model for denormalized unified observations.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

NOTE: In strict compliance with scientific isolation principles, these models contain zero
ground-truth simulation labels (scenario_id, behavioral_label, rationale).
Financial amounts strictly stored as integer Satoshis (BIGINT) and exact BTC (NUMERIC(16, 8)).
"""

from typing import List
from sqlalchemy import (
    BigInteger,
    CHAR,
    CheckConstraint,
    DateTime,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, INET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class UnifiedObservationModel(Base):
    """SIH 26146 denormalized flat observation joining network telemetry and Bitcoin transaction metadata."""

    __tablename__ = "unified_observations"

    observation_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    canonical_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    observation_timestamp: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    src_ip: Mapped[str] = mapped_column(INET, nullable=False, index=True)
    dst_ip: Mapped[str] = mapped_column(INET, nullable=False, index=True)
    src_port: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("src_port BETWEEN 1 AND 65535", name="ck_uni_src_port"),
        nullable=False,
    )
    dst_port: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("dst_port BETWEEN 1 AND 65535", name="ck_uni_dst_port"),
        nullable=False,
    )
    txid: Mapped[str | None] = mapped_column(CHAR(64), nullable=True, index=True)
    input_addresses: Mapped[List[str]] = mapped_column(
        ARRAY(String), nullable=False, server_default=text("'{}'::text[]")
    )
    output_addresses: Mapped[List[str]] = mapped_column(
        ARRAY(String), nullable=False, server_default=text("'{}'::text[]")
    )
    amounts_satoshis: Mapped[List[int]] = mapped_column(
        ARRAY(BigInteger), nullable=False, server_default=text("'{}'::bigint[]")
    )
    total_amount_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("total_amount_satoshis >= 0", name="ck_uni_total_satoshis"),
        nullable=False,
    )
    total_amount_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("total_amount_btc >= 0.0", name="ck_uni_total_btc"),
        nullable=False,
    )
    fee_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("fee_satoshis >= 0", name="ck_uni_fee_satoshis"),
        nullable=False,
    )
    fee_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("fee_btc >= 0.0", name="ck_uni_fee_btc"),
        nullable=False,
    )
    script_type: Mapped[str] = mapped_column(String(20), nullable=False)
    geo_country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    asn: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("asn > 0", name="ck_uni_asn"),
        nullable=False,
    )
    observation_type: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
