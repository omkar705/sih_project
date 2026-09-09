"""SQLAlchemy model for Phase 5 Evidence Graph projection execution runs.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Invariant:
NetworkX MultiDiGraph is an in-memory analytical projection.
This model records operational audit metadata of graph projection runs.
It does NOT store mutable graph nodes or edges.
PostgreSQL remains the sole authoritative persistent source of truth.
"""

import uuid
from sqlalchemy import (
    CHAR,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GraphRunModel(Base):
    """Audit log of an in-memory evidence graph projection build run.
    
    Lifecycle:
        RUNNING -> SUCCESS | FAILED
    """

    __tablename__ = "graph_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    graph_version: Mapped[str] = mapped_column(
        String(20), default="1.0.0", nullable=False
    )
    started_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_nodes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_edges: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ip_nodes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    transaction_nodes_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    address_nodes_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    observed_edges_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    derived_edges_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    canonical_graph_hash: Mapped[str | None] = mapped_column(CHAR(64), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="RUNNING", nullable=False, index=True
    )  # RUNNING, SUCCESS, FAILED
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    validation_summary: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, server_default=text("'{}'::jsonb")
    )
    graph_metadata: Mapped[dict | None] = mapped_column(
        JSONB, nullable=True, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
