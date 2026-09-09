"""Orchestration service for Phase 5 Evidence Graph Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Operational Audit Lifecycle:
   Manages the graph_runs record: RUNNING -> SUCCESS | FAILED.
2. Zero Source Evidence Mutation:
   Graph projection is strictly read-only with respect to Phase 3 evidence
   and Phase 4 correlations. Only the graph_runs audit table is appended/updated.
3. Standard Cryptographic Collision Resistance:
   Deterministic canonical graph representation with SHA-256 and standard
   cryptographic collision resistance. Volatile execution metadata is excluded
   from the canonical graph hash.
"""

from datetime import datetime, timezone
import time
from typing import Optional, Tuple
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models.graph import GraphRunModel
from app.graph.builder import EvidenceGraphBuilder
from app.graph.models import EvidenceGraphProjection
from app.graph.schemas import GraphBuildRequest, GraphBuildSummary
from app.graph.validation import EvidenceGraphValidator, ValidationReport

logger = get_logger("evidence_graph_service")


class EvidenceGraphService:
    """Coordinates in-memory graph projection, canonical hashing, validation, and audit tracking."""

    def __init__(
        self,
        builder: Optional[EvidenceGraphBuilder] = None,
        validator: Optional[EvidenceGraphValidator] = None,
    ) -> None:
        self.builder = builder or EvidenceGraphBuilder()
        self.validator = validator or EvidenceGraphValidator()

    def build_and_validate_projection(
        self, session: Session, request: Optional[GraphBuildRequest] = None
    ) -> Tuple[EvidenceGraphProjection, GraphRunModel]:
        """Execute complete in-memory graph projection workflow with database audit record."""
        req = request or GraphBuildRequest()
        start_time = datetime.now(timezone.utc)

        # 1. Create audit record in RUNNING status
        graph_run = GraphRunModel(
            id=uuid.uuid4(),
            graph_version=req.graph_version,
            started_at=start_time,
            status="RUNNING",
        )
        session.add(graph_run)
        session.flush()

        t0 = time.perf_counter()
        try:
            # 2. Build in-memory projection and compute canonical hash
            projection = self.builder.build_projection(session)

            # 3. Perform 10-point integrity validation if requested
            val_report = None
            if req.validate_projection:
                val_report = self.validator.validate(projection.graph, raise_on_error=True)

            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            completed_time = datetime.now(timezone.utc)

            # 4. Finalize audit record with SUCCESS
            graph_run.completed_at = completed_time
            graph_run.duration_ms = round(elapsed_ms, 2)
            graph_run.total_nodes = projection.graph.number_of_nodes()
            graph_run.total_edges = projection.graph.number_of_edges()
            graph_run.ip_nodes_count = projection.node_counts.get("IP", 0)
            graph_run.transaction_nodes_count = projection.node_counts.get("TRANSACTION", 0)
            graph_run.address_nodes_count = projection.node_counts.get("ADDRESS", 0)
            graph_run.observed_edges_count = projection.observed_edges_count
            graph_run.derived_edges_count = projection.derived_edges_count
            graph_run.canonical_graph_hash = projection.canonical_hash
            graph_run.status = "SUCCESS"
            graph_run.validation_summary = val_report.to_dict() if val_report else {}
            graph_run.graph_metadata = {
                "node_counts": projection.node_counts,
                "edge_counts": projection.edge_counts,
            }
            session.commit()
            session.refresh(graph_run)

            logger.info(
                f"Graph projection run {graph_run.id} succeeded in {elapsed_ms:.1f}ms: "
                f"{graph_run.total_nodes} nodes, {graph_run.total_edges} edges, "
                f"canonical_hash={projection.canonical_hash[:16]}..."
            )
            return projection, graph_run

        except Exception as e:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            logger.error(f"Graph projection run {graph_run.id} failed after {elapsed_ms:.1f}ms: {e}")
            graph_run.completed_at = datetime.now(timezone.utc)
            graph_run.duration_ms = round(elapsed_ms, 2)
            graph_run.status = "FAILED"
            graph_run.error_message = str(e)
            try:
                session.commit()
            except Exception as commit_err:
                logger.error(f"Failed to commit FAILED status for run {graph_run.id}: {commit_err}")
                session.rollback()
            raise

    def get_graph_run(self, session: Session, run_id: uuid.UUID) -> Optional[GraphRunModel]:
        """Fetch a specific graph run audit record by ID."""
        stmt = select(GraphRunModel).where(GraphRunModel.id == run_id)
        return session.execute(stmt).scalar_one_or_none()

    def get_latest_graph_run(self, session: Session) -> Optional[GraphRunModel]:
        """Fetch the most recent graph run audit record."""
        stmt = select(GraphRunModel).order_by(GraphRunModel.started_at.desc()).limit(1)
        return session.execute(stmt).scalar_one_or_none()

    @staticmethod
    def to_summary(graph_run: GraphRunModel) -> GraphBuildSummary:
        """Convert a GraphRunModel to a Pydantic summary DTO."""
        meta = graph_run.graph_metadata or {}
        val = graph_run.validation_summary or {}
        return GraphBuildSummary(
            graph_run_id=graph_run.id,
            status=graph_run.status,
            canonical_graph_hash=graph_run.canonical_graph_hash,
            started_at=graph_run.started_at,
            completed_at=graph_run.completed_at,
            duration_ms=graph_run.duration_ms,
            total_nodes=graph_run.total_nodes,
            total_edges=graph_run.total_edges,
            ip_nodes_count=graph_run.ip_nodes_count,
            transaction_nodes_count=graph_run.transaction_nodes_count,
            address_nodes_count=graph_run.address_nodes_count,
            observed_edges_count=graph_run.observed_edges_count,
            derived_edges_count=graph_run.derived_edges_count,
            node_counts_by_type=meta.get("node_counts", {}),
            edge_counts_by_type=meta.get("edge_counts", {}),
            validation_passed=val.get("is_valid", False),
            validation_summary=val,
            error_message=graph_run.error_message,
        )
