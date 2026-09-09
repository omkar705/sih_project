"""Data persistence and query repository for Phase 9 Investigative Intelligence Layer.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Forensic Invariants:
1. Source Immutability: Phase 3 authoritative evidence (12 tables) and Phase 4–8
   analytical outputs (13 tables) are strictly READ-ONLY.
2. Phase 9 Tables Only: All writes are confined to the 4 Phase 9 tables.
3. Multi-Run Preservation: Historical runs and evaluations coexist cleanly without overwrite.
4. Bounded Queries: All listing queries enforce deterministic pagination and bounds.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple
import uuid

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.db.models.blockchain import (
    AddressTransactionModel,
    BlockchainAddressModel,
    BlockchainTransactionModel,
    TransactionInputModel,
    TransactionOutputModel,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    CorrelationRunModel,
    EvidenceCorrelationModel,
)
from app.db.models.evidence import (
    EvidenceConflictModel,
    QuarantinedRecordModel,
    RecordProvenanceModel,
)
from app.db.models.feature import (
    BehavioralFeatureRecordModel,
    BehavioralFeatureRunModel,
)
from app.db.models.graph import GraphRunModel
from app.db.models.intelligence import (
    InvestigativeExplanationModel,
    InvestigativePriorityModel,
    InvestigativePriorityRunModel,
    InvestigativeSignalModel,
)
from app.db.models.ml import (
    MLAnomalyResultModel,
    MLExplanationModel,
    MLInferenceRunModel,
)
from app.db.models.network import NetworkObservationModel
from app.db.models.temporal import (
    TemporalAnalysisRunModel,
    TemporalFindingModel,
)
from app.intelligence.models import (
    ExplanationResult,
    PriorityEvaluation,
)


class InvestigativeRepository:
    """Repository managing Phase 9 persistence and read-only upstream queries."""

    def __init__(self, db: Session):
        self.db = db

    # =========================================================================
    # Phase 9 Run Management
    # =========================================================================

    def create_priority_run(
        self,
        pipeline_version: str = "1.0.0",
        input_scope: Optional[Dict[str, Any]] = None,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> InvestigativePriorityRunModel:
        """Create a new investigative intelligence execution run."""
        run = InvestigativePriorityRunModel(
            id=uuid.uuid4(),
            pipeline_version=pipeline_version,
            started_at=datetime.now(timezone.utc),
            input_scope=input_scope or {},
            parameters=parameters or {},
            status="RUNNING",
            total_entities_evaluated=0,
            priority_band_counts={},
        )
        self.db.add(run)
        self.db.flush()
        return run

    def complete_priority_run(
        self,
        run_id: uuid.UUID,
        total_entities_evaluated: int,
        priority_band_counts: Dict[str, int],
        canonical_result_hash: str,
        duration_ms: float,
    ) -> InvestigativePriorityRunModel:
        """Mark an investigative priority run as successfully completed."""
        stmt = select(InvestigativePriorityRunModel).where(
            InvestigativePriorityRunModel.id == run_id
        )
        run = self.db.execute(stmt).scalar_one()
        run.status = "SUCCESS"
        run.completed_at = datetime.now(timezone.utc)
        run.duration_ms = duration_ms
        run.total_entities_evaluated = total_entities_evaluated
        run.priority_band_counts = priority_band_counts
        run.canonical_result_hash = canonical_result_hash
        self.db.flush()
        return run

    def fail_priority_run(
        self, run_id: uuid.UUID, error_message: str
    ) -> InvestigativePriorityRunModel:
        """Mark an investigative priority run as failed."""
        stmt = select(InvestigativePriorityRunModel).where(
            InvestigativePriorityRunModel.id == run_id
        )
        run = self.db.execute(stmt).scalar_one()
        run.status = "FAILED"
        run.completed_at = datetime.now(timezone.utc)
        run.error_message = error_message
        self.db.flush()
        return run

    def get_priority_run(
        self, run_id: uuid.UUID
    ) -> Optional[InvestigativePriorityRunModel]:
        """Fetch priority run by UUID."""
        stmt = select(InvestigativePriorityRunModel).where(
            InvestigativePriorityRunModel.id == run_id
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_completed_priority_run(
        self,
    ) -> Optional[InvestigativePriorityRunModel]:
        """Fetch the most recent successfully completed priority run."""
        stmt = (
            select(InvestigativePriorityRunModel)
            .where(InvestigativePriorityRunModel.status == "SUCCESS")
            .order_by(desc(InvestigativePriorityRunModel.started_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_priority_runs(
        self, limit: int = 50, offset: int = 0
    ) -> Tuple[int, List[InvestigativePriorityRunModel]]:
        """List historical priority runs with deterministic pagination."""
        safe_limit = min(max(1, limit), 100)
        safe_offset = max(0, offset)

        count_stmt = select(func.count(InvestigativePriorityRunModel.id))
        total = self.db.execute(count_stmt).scalar_one()

        stmt = (
            select(InvestigativePriorityRunModel)
            .order_by(desc(InvestigativePriorityRunModel.started_at))
            .limit(safe_limit)
            .offset(safe_offset)
        )
        items = list(self.db.execute(stmt).scalars().all())
        return total, items

    # =========================================================================
    # Phase 9 Priorities & Explanations Persistence
    # =========================================================================

    def persist_evaluations_and_explanations(
        self,
        run_id: uuid.UUID,
        evaluations: Sequence[PriorityEvaluation],
        explanations: Sequence[ExplanationResult],
    ) -> None:
        """Persist ranked priority evaluations, contributing signals, and 7-point explanations."""
        # Explanations mapped by (entity_type, entity_id)
        expl_map = {
            (ex.entity_type, ex.entity_id): ex for ex in explanations
        }

        for ev in evaluations:
            priority_row = InvestigativePriorityModel(
                id=uuid.uuid4(),
                priority_run_id=run_id,
                entity_type=ev.entity_type,
                entity_id=ev.entity_id,
                priority_score=ev.priority_score,
                priority_band=ev.priority_band.value,
                priority_rank=ev.priority_rank,
                subsystem_scores=ev.subsystem_scores,
                active_subsystems_count=sum(
                    1 for v in ev.subsystem_scores.values() if v > 0.0
                ),
                independent_evidence_count=len(ev.supporting_provenance_ids),
                total_signals_count=len(ev.signals),
                confidence_score=ev.confidence_score,
                confidence_band=ev.confidence_band.value,
                uncertainty_summary=ev.uncertainty_summary,
                suggested_actions=ev.suggested_actions,
                supporting_provenance_ids=ev.supporting_provenance_ids,
                deterministic_priority_key=ev.deterministic_priority_key,
            )
            self.db.add(priority_row)
            self.db.flush()

            # Persist contributing signals
            for sig in ev.signals:
                sig_row = InvestigativeSignalModel(
                    id=uuid.uuid4(),
                    priority_id=priority_row.id,
                    entity_type=sig.entity_type,
                    entity_id=sig.entity_id,
                    source_subsystem=sig.source_subsystem.value,
                    signal_type=sig.signal_type,
                    raw_value=sig.raw_value,
                    raw_unit=sig.raw_unit,
                    normalized_intensity=sig.normalized_intensity,
                    normalization_method=sig.normalization_method,
                    evidence_class=sig.evidence_class.value,
                    analytical_description=sig.analytical_description,
                    supporting_evidence_table=sig.supporting_evidence_table,
                    supporting_evidence_id=sig.supporting_evidence_id,
                    supporting_provenance_ids=sig.supporting_provenance_ids,
                )
                self.db.add(sig_row)

            # Persist explanation
            expl = expl_map.get((ev.entity_type, ev.entity_id))
            if expl:
                expl_row = InvestigativeExplanationModel(
                    id=uuid.uuid4(),
                    priority_id=priority_row.id,
                    entity_type=expl.entity_type,
                    entity_id=expl.entity_id,
                    narrative_summary=expl.narrative_summary,
                    contributing_subsystems=expl.contributing_subsystems,
                    contributing_signals=expl.contributing_signals,
                    evidence_summary=expl.evidence_summary,
                    uncertainty_statement=expl.uncertainty_statement,
                    recommended_actions=expl.recommended_actions,
                )
                self.db.add(expl_row)

        self.db.flush()

    # =========================================================================
    # Phase 9 Query Operations
    # =========================================================================

    def list_priorities(
        self,
        run_id: Optional[uuid.UUID] = None,
        entity_type: Optional[str] = None,
        priority_band: Optional[str] = None,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[int, List[InvestigativePriorityModel]]:
        """List prioritized entities with filters and deterministic ranking."""
        safe_limit = min(max(1, limit), 100)
        safe_offset = max(0, offset)

        effective_run_id = run_id
        if effective_run_id is None:
            latest_run = self.get_latest_completed_priority_run()
            if not latest_run:
                return 0, []
            effective_run_id = latest_run.id

        conditions = [InvestigativePriorityModel.priority_run_id == effective_run_id]

        if entity_type:
            conditions.append(
                InvestigativePriorityModel.entity_type == entity_type.strip().upper()
            )
        if priority_band:
            conditions.append(
                InvestigativePriorityModel.priority_band == priority_band.strip().upper()
            )
        if min_score is not None:
            conditions.append(InvestigativePriorityModel.priority_score >= min_score)
        if max_score is not None:
            conditions.append(InvestigativePriorityModel.priority_score <= max_score)

        count_stmt = select(func.count(InvestigativePriorityModel.id)).where(
            and_(*conditions)
        )
        total = self.db.execute(count_stmt).scalar_one()

        stmt = (
            select(InvestigativePriorityModel)
            .where(and_(*conditions))
            .order_by(
                desc(InvestigativePriorityModel.priority_score),
                InvestigativePriorityModel.entity_id,
            )
            .limit(safe_limit)
            .offset(safe_offset)
        )
        items = list(self.db.execute(stmt).scalars().all())
        return total, items

    def get_priority_for_entity(
        self,
        entity_type: str,
        entity_id: str,
        run_id: Optional[uuid.UUID] = None,
    ) -> Optional[InvestigativePriorityModel]:
        """Fetch priority record for a specific entity."""
        effective_run_id = run_id
        if effective_run_id is None:
            latest_run = self.get_latest_completed_priority_run()
            if not latest_run:
                return None
            effective_run_id = latest_run.id

        stmt = select(InvestigativePriorityModel).where(
            and_(
                InvestigativePriorityModel.priority_run_id == effective_run_id,
                InvestigativePriorityModel.entity_type == entity_type.strip().upper(),
                InvestigativePriorityModel.entity_id == entity_id.strip(),
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_explanation_for_entity(
        self,
        entity_type: str,
        entity_id: str,
        run_id: Optional[uuid.UUID] = None,
    ) -> Optional[InvestigativeExplanationModel]:
        """Fetch explanation for a specific entity."""
        priority = self.get_priority_for_entity(entity_type, entity_id, run_id)
        if not priority:
            return None

        stmt = select(InvestigativeExplanationModel).where(
            InvestigativeExplanationModel.priority_id == priority.id
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_signals_for_priority(
        self, priority_id: uuid.UUID
    ) -> List[InvestigativeSignalModel]:
        """Fetch all contributing signals for a priority evaluation."""
        stmt = (
            select(InvestigativeSignalModel)
            .where(InvestigativeSignalModel.priority_id == priority_id)
            .order_by(desc(InvestigativeSignalModel.normalized_intensity))
        )
        return list(self.db.execute(stmt).scalars().all())

    # =========================================================================
    # Read-Only Queries from Upstream Phases 3–8
    # =========================================================================

    def get_latest_inference_run(self) -> Optional[MLInferenceRunModel]:
        """Fetch latest successful ML inference run (read-only)."""
        stmt = (
            select(MLInferenceRunModel)
            .where(MLInferenceRunModel.status == "SUCCESS")
            .order_by(desc(MLInferenceRunModel.started_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_feature_run(self) -> Optional[BehavioralFeatureRunModel]:
        """Fetch latest successful behavioral feature run (read-only)."""
        stmt = (
            select(BehavioralFeatureRunModel)
            .where(BehavioralFeatureRunModel.status == "SUCCESS")
            .order_by(desc(BehavioralFeatureRunModel.started_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_temporal_run(self) -> Optional[TemporalAnalysisRunModel]:
        """Fetch latest successful temporal analysis run (read-only)."""
        stmt = (
            select(TemporalAnalysisRunModel)
            .where(TemporalAnalysisRunModel.status == "SUCCESS")
            .order_by(desc(TemporalAnalysisRunModel.started_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_latest_correlation_run(self) -> Optional[CorrelationRunModel]:
        """Fetch latest successful correlation run (read-only)."""
        stmt = (
            select(CorrelationRunModel)
            .where(CorrelationRunModel.status.in_(["SUCCESS", "PARTIAL_SUCCESS"]))
            .order_by(desc(CorrelationRunModel.started_at))
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def fetch_ml_results(
        self, inference_run_id: uuid.UUID
    ) -> List[MLAnomalyResultModel]:
        """Fetch all ML anomaly results for an inference run (read-only)."""
        stmt = select(MLAnomalyResultModel).where(
            MLAnomalyResultModel.inference_run_id == inference_run_id
        )
        return list(self.db.execute(stmt).scalars().all())

    def fetch_ml_explanations(
        self, inference_run_id: uuid.UUID
    ) -> Dict[uuid.UUID, MLExplanationModel]:
        """Fetch all ML post-hoc explanations for an inference run mapped by anomaly_result_id (read-only)."""
        stmt = (
            select(MLExplanationModel)
            .join(
                MLAnomalyResultModel,
                MLExplanationModel.anomaly_result_id == MLAnomalyResultModel.id,
            )
            .where(MLAnomalyResultModel.inference_run_id == inference_run_id)
        )
        explanations = list(self.db.execute(stmt).scalars().all())
        return {ex.anomaly_result_id: ex for ex in explanations}

    def fetch_temporal_findings(
        self, temporal_run_id: uuid.UUID
    ) -> List[TemporalFindingModel]:
        """Fetch all temporal findings for a run (read-only)."""
        stmt = select(TemporalFindingModel).where(
            TemporalFindingModel.analysis_run_id == temporal_run_id
        )
        return list(self.db.execute(stmt).scalars().all())

    def fetch_correlations(
        self, correlation_run_id: uuid.UUID
    ) -> Tuple[List[EvidenceCorrelationModel], Dict[int, List[int]]]:
        """Fetch all correlations and supporting provenance IDs for a run (read-only)."""
        stmt = select(EvidenceCorrelationModel).where(
            EvidenceCorrelationModel.correlation_run_id == correlation_run_id
        )
        corrs = list(self.db.execute(stmt).scalars().all())

        corr_uuid_to_id = {c.correlation_id: c.id for c in corrs}
        corr_uuids = list(corr_uuid_to_id.keys())
        prov_map: Dict[int, List[int]] = {}
        if corr_uuids:
            link_stmt = select(
                CorrelationEvidenceLinkModel.correlation_id,
                CorrelationEvidenceLinkModel.record_provenance_id,
            ).where(CorrelationEvidenceLinkModel.correlation_id.in_(corr_uuids))
            for c_uuid, prov_id in self.db.execute(link_stmt).all():
                c_id = corr_uuid_to_id.get(c_uuid)
                if c_id is not None:
                    prov_map.setdefault(c_id, []).append(prov_id)

        return corrs, prov_map

    def fetch_behavioral_features(
        self, feature_run_id: uuid.UUID
    ) -> List[BehavioralFeatureRecordModel]:
        """Fetch all behavioral feature records for a run (read-only)."""
        stmt = select(BehavioralFeatureRecordModel).where(
            BehavioralFeatureRecordModel.feature_run_id == feature_run_id
        )
        return list(self.db.execute(stmt).scalars().all())

    def check_entity_conflicts_or_quarantine(
        self, entity_type: str, entity_id: str
    ) -> bool:
        """Check whether entity has recorded conflicts or quarantined records in Phase 3 (read-only)."""
        # Check conflicts
        conflict_stmt = (
            select(func.count(EvidenceConflictModel.id))
            .where(
                and_(
                    EvidenceConflictModel.entity_type == entity_type.strip().upper(),
                    EvidenceConflictModel.entity_id == entity_id.strip(),
                )
            )
            .limit(1)
        )
        conflict_count = self.db.execute(conflict_stmt).scalar_one()
        if conflict_count > 0:
            return True

        # Check quarantined records
        quarantine_stmt = (
            select(func.count(QuarantinedRecordModel.quarantine_id))
            .where(
                or_(
                    QuarantinedRecordModel.source_record_identifier == entity_id.strip(),
                    QuarantinedRecordModel.raw_record_snippet.contains(entity_id.strip()),
                )
            )
            .limit(1)
        )
        quarantine_count = self.db.execute(quarantine_stmt).scalar_one()
        return quarantine_count > 0

    # =========================================================================
    # Timeline & Graph Queries (Read-Only)
    # =========================================================================

    def fetch_entity_timeline(
        self, entity_type: str, entity_id: str, limit: int = 50, offset: int = 0
    ) -> Tuple[int, List[Dict[str, Any]]]:
        """Fetch chronological timeline events combining network, blockchain, and temporal records."""
        events: List[Dict[str, Any]] = []
        e_type = entity_type.strip().upper()
        e_id = entity_id.strip()

        # 1. Network Observations
        if e_type == "IP":
            clean_ip = e_id
            if clean_ip.lower().startswith("ip:"):
                clean_ip = clean_ip[3:].strip()

            is_valid_ip = False
            try:
                import ipaddress
                ipaddress.ip_address(clean_ip)
                is_valid_ip = True
            except ValueError:
                pass

            if is_valid_ip:
                net_stmt = (
                    select(NetworkObservationModel)
                    .where(
                        or_(
                            NetworkObservationModel.src_ip == clean_ip,
                            NetworkObservationModel.dst_ip == clean_ip,
                        )
                    )
                    .order_by(NetworkObservationModel.observation_timestamp)
                    .limit(100)
                )
                for obs in self.db.execute(net_stmt).scalars().all():
                    events.append(
                        {
                            "id": str(obs.id),
                            "timestamp": obs.observation_timestamp,
                            "event_type": "NETWORK_PACKET_OBSERVATION",
                            "evidence_class": "OBSERVED",
                            "description": f"Network traffic: {obs.src_ip}:{obs.src_port} -> {obs.dst_ip}:{obs.dst_port} ({obs.relay_protocol})",
                            "source_table": "network_observations",
                            "details": {
                                "src_ip": str(obs.src_ip),
                                "dst_ip": str(obs.dst_ip),
                                "protocol": obs.relay_protocol,
                                "packet_count": 1,
                                "byte_count": obs.packet_size_bytes,
                            },
                        }
                    )

        # 2. Blockchain Transactions
        if e_type == "TRANSACTION":
            tx_stmt = select(BlockchainTransactionModel).where(
                BlockchainTransactionModel.txid == e_id
            )
            tx = self.db.execute(tx_stmt).scalar_one_or_none()
            if tx:
                events.append(
                    {
                        "id": str(tx.txid),
                        "timestamp": tx.block_timestamp,
                        "event_type": "BLOCKCHAIN_TRANSACTION_BROADCAST",
                        "evidence_class": "OBSERVED",
                        "description": f"Transaction confirmed in block {tx.block_height} with fee {tx.fee_satoshis} Satoshis",
                        "source_table": "blockchain_transactions",
                        "details": {
                            "block_height": tx.block_height,
                            "fee_satoshis": tx.fee_satoshis,
                            "input_count": tx.input_count,
                            "output_count": tx.output_count,
                        },
                    }
                )

        # 3. Address Activity
        if e_type == "ADDRESS":
            addr_stmt = (
                select(AddressTransactionModel, BlockchainTransactionModel)
                .join(
                    BlockchainTransactionModel,
                    AddressTransactionModel.txid == BlockchainTransactionModel.txid,
                )
                .where(AddressTransactionModel.address == e_id)
                .order_by(BlockchainTransactionModel.block_timestamp)
                .limit(100)
            )
            for addr_tx, tx in self.db.execute(addr_stmt).all():
                events.append(
                    {
                        "id": f"{addr_tx.address}_{addr_tx.txid}",
                        "timestamp": tx.block_timestamp,
                        "event_type": f"ADDRESS_TRANSACTION_{addr_tx.direction.upper()}",
                        "evidence_class": "OBSERVED",
                        "description": f"Address {addr_tx.direction} {addr_tx.amount_satoshis:,.0f} Satoshis in tx {tx.txid[:16]}...",
                        "source_table": "address_transactions",
                        "details": {
                            "txid": tx.txid,
                            "direction": addr_tx.direction,
                            "amount_satoshis": addr_tx.amount_satoshis,
                            "block_height": tx.block_height,
                        },
                    }
                )

        # 4. Temporal Findings
        temp_stmt = (
            select(TemporalFindingModel)
            .where(
                and_(
                    TemporalFindingModel.entity_type == e_type,
                    TemporalFindingModel.entity_id == e_id,
                )
            )
            .order_by(TemporalFindingModel.window_start)
            .limit(50)
        )
        for f in self.db.execute(temp_stmt).scalars().all():
            events.append(
                {
                    "id": str(f.id),
                    "timestamp": f.window_start,
                    "event_type": f"TEMPORAL_ANALYTICAL_FINDING_{f.finding_type}",
                    "evidence_class": f.evidence_class,
                    "description": f.explanation,
                    "source_table": "temporal_findings",
                    "details": {
                        "window_end": f.window_end.isoformat(),
                        "event_count": f.event_count,
                        "elapsed_seconds": f.elapsed_seconds,
                        "value_satoshis": f.value_satoshis,
                    },
                }
            )

        # Sort all chronologically
        events.sort(key=lambda x: x["timestamp"])
        total = len(events)
        safe_limit = min(max(1, limit), 100)
        safe_offset = max(0, offset)
        paged_events = events[safe_offset : safe_offset + safe_limit]

        return total, paged_events

    def fetch_entity_graph_neighborhood(
        self, entity_type: str, entity_id: str, hops: int = 1
    ) -> Dict[str, Any]:
        """Fetch structured graph neighborhood (nodes and edges) for Phase 10 visualization."""
        nodes: Dict[str, Dict[str, Any]] = {}
        edges: List[Dict[str, Any]] = []
        e_type = entity_type.strip().upper()
        e_id = entity_id.strip()

        # Root node
        nodes[e_id] = {
            "id": e_id,
            "label": f"{e_type}:{e_id[:16]}..." if len(e_id) > 16 else f"{e_type}:{e_id}",
            "type": e_type,
            "attributes": {"is_target": True},
        }

        # 1. IP Neighborhood via Correlations
        if e_type == "IP":
            corr_stmt = (
                select(EvidenceCorrelationModel)
                .where(
                    or_(
                        and_(
                            EvidenceCorrelationModel.source_entity_type == "IP",
                            EvidenceCorrelationModel.source_entity_id == e_id,
                        ),
                        and_(
                            EvidenceCorrelationModel.target_entity_type == "IP",
                            EvidenceCorrelationModel.target_entity_id == e_id,
                        ),
                    )
                )
                .limit(50)
            )
            for c in self.db.execute(corr_stmt).scalars().all():
                other_type = (
                    c.target_entity_type
                    if c.source_entity_id == e_id
                    else c.source_entity_type
                )
                other_id = (
                    c.target_entity_id
                    if c.source_entity_id == e_id
                    else c.source_entity_id
                )

                nodes[other_id] = {
                    "id": other_id,
                    "label": f"{other_type}:{other_id[:16]}...",
                    "type": other_type,
                    "attributes": {},
                }
                edges.append(
                    {
                        "id": f"corr_{c.id}",
                        "source": c.source_entity_id,
                        "target": c.target_entity_id,
                        "relationship_type": c.correlation_type,
                        "evidence_class": c.evidence_class,
                        "weight": 1.0,
                        "attributes": {"semantics": c.relationship_semantics},
                    }
                )

        # 2. ADDRESS Neighborhood via Transactions
        elif e_type == "ADDRESS":
            addr_stmt = (
                select(AddressTransactionModel)
                .where(AddressTransactionModel.address == e_id)
                .limit(50)
            )
            for at in self.db.execute(addr_stmt).scalars().all():
                tx_id = at.txid
                nodes[tx_id] = {
                    "id": tx_id,
                    "label": f"TX:{tx_id[:12]}...",
                    "type": "TRANSACTION",
                    "attributes": {},
                }
                edges.append(
                    {
                        "id": f"addr_tx_{at.address}_{tx_id}",
                        "source": e_id if at.direction == "sent" else tx_id,
                        "target": tx_id if at.direction == "sent" else e_id,
                        "relationship_type": f"TX_{at.direction.upper()}",
                        "evidence_class": "OBSERVED",
                        "weight": float(at.amount_satoshis) / 1e8 if at.amount_satoshis else 1.0,
                        "attributes": {"amount_satoshis": at.amount_satoshis},
                    }
                )

        # 3. TRANSACTION Neighborhood via Inputs/Outputs
        elif e_type == "TRANSACTION":
            in_stmt = (
                select(TransactionInputModel)
                .where(TransactionInputModel.txid == e_id)
                .limit(25)
            )
            for ti in self.db.execute(in_stmt).scalars().all():
                prev_tx = ti.prev_txid
                nodes[prev_tx] = {
                    "id": prev_tx,
                    "label": f"TX:{prev_tx[:12]}...",
                    "type": "TRANSACTION",
                    "attributes": {},
                }
                edges.append(
                    {
                        "id": f"in_{e_id}_{ti.input_index}",
                        "source": prev_tx,
                        "target": e_id,
                        "relationship_type": "SPENDS_OUTPUT",
                        "evidence_class": "OBSERVED",
                        "weight": 1.0,
                        "attributes": {"input_index": ti.input_index},
                    }
                )

            out_stmt = (
                select(TransactionOutputModel)
                .where(TransactionOutputModel.txid == e_id)
                .limit(25)
            )
            for to in self.db.execute(out_stmt).scalars().all():
                if to.script_address:
                    addr_id = to.script_address
                    nodes[addr_id] = {
                        "id": addr_id,
                        "label": f"ADDR:{addr_id[:12]}...",
                        "type": "ADDRESS",
                        "attributes": {},
                    }
                    edges.append(
                        {
                            "id": f"out_{e_id}_{to.output_index}",
                            "source": e_id,
                            "target": addr_id,
                            "relationship_type": "CREATES_OUTPUT",
                            "evidence_class": "OBSERVED",
                            "weight": float(to.value_satoshis) / 1e8 if to.value_satoshis else 1.0,
                            "attributes": {"value_satoshis": to.value_satoshis},
                        }
                    )

        return {
            "entity_type": e_type,
            "entity_id": e_id,
            "hops": hops,
            "nodes": list(nodes.values()),
            "edges": edges,
        }
