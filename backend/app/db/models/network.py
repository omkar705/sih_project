"""SQLAlchemy model for network telemetry observations.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

NOTE: In strict compliance with scientific isolation principles, these models contain zero
ground-truth simulation labels (scenario_id, behavioral_label, rationale).
Packet size constraint safely enforces standard IP limits: [0, 65535].
"""

from sqlalchemy import (
    BigInteger,
    CHAR,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class NetworkObservationModel(Base):
    """P2P network telemetry observation event.
    
    Identified deterministically by observation_fingerprint:
    sha256(timestamp || src_ip || dst_ip || src_port || dst_port || coalesce(txid, ''))
    """

    __tablename__ = "network_observations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    observation_fingerprint: Mapped[str] = mapped_column(
        CHAR(64), unique=True, nullable=False, index=True
    )
    source_observation_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    observation_timestamp: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    src_ip: Mapped[str] = mapped_column(INET, nullable=False, index=True)
    dst_ip: Mapped[str] = mapped_column(INET, nullable=False, index=True)
    src_port: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("src_port BETWEEN 1 AND 65535", name="ck_net_src_port"),
        nullable=False,
    )
    dst_port: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("dst_port BETWEEN 1 AND 65535", name="ck_net_dst_port"),
        nullable=False,
    )
    txid: Mapped[str | None] = mapped_column(CHAR(64), nullable=True, index=True)
    geo_country: Mapped[str] = mapped_column(CHAR(2), nullable=False)
    asn: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("asn > 0", name="ck_net_asn"),
        nullable=False,
    )
    packet_size_bytes: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint(
            "packet_size_bytes >= 0 AND packet_size_bytes <= 65535",
            name="ck_net_packet_size",
        ),
        nullable=False,
    )
    relay_protocol: Mapped[str] = mapped_column(
        String(30), default="bitcoin-p2p", nullable=False
    )
    canonical_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
