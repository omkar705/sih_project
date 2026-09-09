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
from app.db.models.unified import UnifiedObservationModel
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

    def _fetch_1hop_connections(
        self,
        e_type: str,
        e_id: str,
        nodes: Dict[str, Dict[str, Any]],
        edges: Dict[str, Dict[str, Any]],
    ) -> List[Tuple[str, str]]:
        """Fetch 1-hop connections for an entity, updating nodes and edges in-place.

        Returns newly discovered (entity_type, entity_id) pairs.
        """
        new_entities: List[Tuple[str, str]] = []

        if e_type == "IP":
            clean_ip = e_id.replace("ip:", "").strip()
            # 1. Correlations where IP is source or target
            corr_stmt = (
                select(EvidenceCorrelationModel)
                .where(
                    or_(
                        and_(
                            EvidenceCorrelationModel.source_entity_type == "IP",
                            or_(
                                EvidenceCorrelationModel.source_entity_id == e_id,
                                EvidenceCorrelationModel.source_entity_id == clean_ip,
                            ),
                        ),
                        and_(
                            EvidenceCorrelationModel.target_entity_type == "IP",
                            or_(
                                EvidenceCorrelationModel.target_entity_id == e_id,
                                EvidenceCorrelationModel.target_entity_id == clean_ip,
                            ),
                        ),
                    )
                )
                .limit(50)
            )
            for c in self.db.execute(corr_stmt).scalars().all():
                other_type = (
                    c.target_entity_type
                    if c.source_entity_id in (e_id, clean_ip)
                    else c.source_entity_type
                )
                other_id = (
                    c.target_entity_id
                    if c.source_entity_id in (e_id, clean_ip)
                    else c.source_entity_id
                )
                if other_id not in nodes:
                    nodes[other_id] = {
                        "id": other_id,
                        "label": f"{other_type}:{other_id[:16]}..." if len(other_id) > 16 else f"{other_type}:{other_id}",
                        "type": other_type,
                        "epistemic_status": "OBSERVED" if c.evidence_class == "OBSERVED" else "DERIVED",
                        "attributes": {},
                    }
                    new_entities.append((other_type, other_id))

                edge_id = f"corr_{c.id}"
                if edge_id not in edges:
                    edges[edge_id] = {
                        "id": edge_id,
                        "source": c.source_entity_id,
                        "target": c.target_entity_id,
                        "relationship_type": c.correlation_type,
                        "evidence_class": c.evidence_class,
                        "weight": 1.0,
                        "correlation_id": str(c.id),
                        "epistemic_status": "OBSERVED" if c.evidence_class == "OBSERVED" else "DERIVED",
                        "caveats": "Network co-observation; does not establish transaction origin or criminal association.",
                        "attributes": {"semantics": c.relationship_semantics},
                    }

            # 2. Direct network observations linking IP to TX
            net_stmt = (
                select(NetworkObservationModel)
                .where(
                    or_(
                        NetworkObservationModel.src_ip == clean_ip,
                        NetworkObservationModel.dst_ip == clean_ip,
                    )
                )
                .limit(30)
            )
            for net in self.db.execute(net_stmt).scalars().all():
                if net.txid:
                    tx_id = str(net.txid).strip()
                    if tx_id not in nodes:
                        nodes[tx_id] = {
                            "id": tx_id,
                            "label": f"TX:{tx_id[:12]}...",
                            "type": "TRANSACTION",
                            "epistemic_status": "OBSERVED",
                            "timestamp": net.observation_timestamp,
                            "attributes": {},
                        }
                        new_entities.append(("TRANSACTION", tx_id))
                    edge_id = f"net_obs_{net.id}_{e_id}_{tx_id}"
                    if edge_id not in edges:
                        edges[edge_id] = {
                            "id": edge_id,
                            "source": e_id,
                            "target": tx_id,
                            "relationship_type": "NETWORK_OBSERVED_TRANSACTION",
                            "evidence_class": "OBSERVED",
                            "weight": 1.0,
                            "timestamp": net.observation_timestamp,
                            "txid": tx_id,
                            "epistemic_status": "OBSERVED",
                            "caveats": "Network observation; does not establish transaction origin or control.",
                            "attributes": {
                                "asn": net.asn,
                                "country": str(net.geo_country).strip(),
                            },
                        }

        elif e_type == "ADDRESS":
            addr_stmt = (
                select(AddressTransactionModel)
                .where(AddressTransactionModel.address == e_id)
                .limit(50)
            )
            for at in self.db.execute(addr_stmt).scalars().all():
                tx_id = at.txid
                if tx_id not in nodes:
                    nodes[tx_id] = {
                        "id": tx_id,
                        "label": f"TX:{tx_id[:12]}...",
                        "type": "TRANSACTION",
                        "epistemic_status": "OBSERVED",
                        "attributes": {},
                    }
                    new_entities.append(("TRANSACTION", tx_id))

                edge_id = f"addr_tx_{at.address}_{tx_id}_{at.direction}"
                if edge_id not in edges:
                    edges[edge_id] = {
                        "id": edge_id,
                        "source": e_id if at.direction == "sent" else tx_id,
                        "target": tx_id if at.direction == "sent" else e_id,
                        "relationship_type": f"TX_{at.direction.upper()}",
                        "evidence_class": "OBSERVED",
                        "weight": float(at.amount_satoshis) / 1e8 if at.amount_satoshis else 1.0,
                        "txid": tx_id,
                        "epistemic_status": "OBSERVED",
                        "caveats": "Blockchain transaction output/input association.",
                        "attributes": {"amount_satoshis": at.amount_satoshis, "direction": at.direction},
                    }

        elif e_type == "TRANSACTION":
            # Inputs
            in_stmt = (
                select(TransactionInputModel)
                .where(TransactionInputModel.txid == e_id)
                .limit(25)
            )
            for ti in self.db.execute(in_stmt).scalars().all():
                prev_tx = ti.prev_txid
                if prev_tx and prev_tx not in nodes:
                    nodes[prev_tx] = {
                        "id": prev_tx,
                        "label": f"TX:{prev_tx[:12]}...",
                        "type": "TRANSACTION",
                        "epistemic_status": "OBSERVED",
                        "attributes": {},
                    }
                    new_entities.append(("TRANSACTION", prev_tx))

                if prev_tx:
                    edge_id = f"in_{e_id}_{ti.input_index}"
                    if edge_id not in edges:
                        edges[edge_id] = {
                            "id": edge_id,
                            "source": prev_tx,
                            "target": e_id,
                            "relationship_type": "SPENDS_OUTPUT",
                            "evidence_class": "OBSERVED",
                            "weight": 1.0,
                            "txid": e_id,
                            "epistemic_status": "OBSERVED",
                            "caveats": "Confirmed on-chain UTXO spend.",
                            "attributes": {"input_index": ti.input_index},
                        }

            # Outputs
            out_stmt = (
                select(TransactionOutputModel)
                .where(TransactionOutputModel.txid == e_id)
                .limit(25)
            )
            for to in self.db.execute(out_stmt).scalars().all():
                if to.script_address:
                    addr_id = to.script_address
                    if addr_id not in nodes:
                        nodes[addr_id] = {
                            "id": addr_id,
                            "label": f"ADDR:{addr_id[:12]}...",
                            "type": "ADDRESS",
                            "epistemic_status": "OBSERVED",
                            "attributes": {},
                        }
                        new_entities.append(("ADDRESS", addr_id))

                    edge_id = f"out_{e_id}_{to.output_index}"
                    if edge_id not in edges:
                        edges[edge_id] = {
                            "id": edge_id,
                            "source": e_id,
                            "target": addr_id,
                            "relationship_type": "CREATES_OUTPUT",
                            "evidence_class": "OBSERVED",
                            "weight": float(to.value_satoshis) / 1e8 if to.value_satoshis else 1.0,
                            "txid": e_id,
                            "epistemic_status": "OBSERVED",
                            "caveats": "Confirmed on-chain UTXO creation.",
                            "attributes": {"value_satoshis": to.value_satoshis, "output_index": to.output_index},
                        }

            # Connected network observations for this transaction
            net_stmt = (
                select(NetworkObservationModel)
                .where(NetworkObservationModel.txid == e_id)
                .limit(20)
            )
            for net in self.db.execute(net_stmt).scalars().all():
                ip_addr = str(net.src_ip).strip()
                if ip_addr not in nodes:
                    nodes[ip_addr] = {
                        "id": ip_addr,
                        "label": f"IP:{ip_addr}",
                        "type": "IP",
                        "epistemic_status": "OBSERVED",
                        "country": str(net.geo_country).strip(),
                        "asn": str(net.asn),
                        "timestamp": net.observation_timestamp,
                        "attributes": {},
                    }
                    new_entities.append(("IP", ip_addr))

                edge_id = f"net_obs_{net.id}_{ip_addr}_{e_id}"
                if edge_id not in edges:
                    edges[edge_id] = {
                        "id": edge_id,
                        "source": ip_addr,
                        "target": e_id,
                        "relationship_type": "NETWORK_OBSERVED_TRANSACTION",
                        "evidence_class": "OBSERVED",
                        "weight": 1.0,
                        "timestamp": net.observation_timestamp,
                        "txid": e_id,
                        "epistemic_status": "OBSERVED",
                        "caveats": "Network observation; does not establish transaction origin or control.",
                        "attributes": {"asn": net.asn, "country": str(net.geo_country).strip()},
                    }

        return new_entities

    def fetch_entity_graph_neighborhood(
        self, entity_type: str, entity_id: str, hops: int = 1
    ) -> Dict[str, Any]:
        """Fetch structured graph neighborhood (nodes and edges) for Phase 10 visualization.

        Supports bounded 1-hop and 2-hop progressive expansion with priority and ML anomaly
        enrichment, preserving forensic evidence classification.
        """
        nodes: Dict[str, Dict[str, Any]] = {}
        edges: Dict[str, Dict[str, Any]] = {}
        e_type = entity_type.strip().upper()
        e_id = entity_id.strip()

        # Root node
        nodes[e_id] = {
            "id": e_id,
            "label": f"{e_type}:{e_id[:16]}..." if len(e_id) > 16 else f"{e_type}:{e_id}",
            "type": e_type,
            "epistemic_status": "OBSERVED",
            "attributes": {"is_target": True},
        }

        # 1. Fetch Hop 1 connections
        hop1_new = self._fetch_1hop_connections(e_type, e_id, nodes, edges)

        # 2. Fetch Hop 2 connections if requested (bounded to up to 10 entities)
        if hops >= 2:
            for cand_type, cand_id in hop1_new[:10]:
                self._fetch_1hop_connections(cand_type, cand_id, nodes, edges)

        # 3. Metadata Enrichment for all collected nodes
        node_ids = list(nodes.keys())
        if node_ids:
            # Generate prefix variants to match priority/ML records robustly
            query_ids = set(node_ids)
            for nid in node_ids:
                raw = nid.split(":", 1)[-1]
                query_ids.add(raw)
                query_ids.add(f"ip:{raw}")
                query_ids.add(f"tx:{raw}")
                query_ids.add(f"address:{raw}")

            # 3a. Priority evaluation enrichment
            p_stmt = (
                select(InvestigativePriorityModel)
                .where(InvestigativePriorityModel.entity_id.in_(list(query_ids)))
            )
            for p in self.db.execute(p_stmt).scalars().all():
                raw_p = p.entity_id.split(":", 1)[-1]
                matched_keys = [k for k in nodes if k == p.entity_id or k == raw_p or k.split(":", 1)[-1] == raw_p]
                for mk in matched_keys:
                    nodes[mk]["priority_score"] = float(p.priority_score)
                    nodes[mk]["priority_band"] = p.priority_band

            # 3b. ML Anomaly enrichment
            ml_stmt = (
                select(MLAnomalyResultModel)
                .where(MLAnomalyResultModel.entity_id.in_(list(query_ids)))
            )
            for ml in self.db.execute(ml_stmt).scalars().all():
                raw_ml = ml.entity_id.split(":", 1)[-1]
                matched_keys = [k for k in nodes if k == ml.entity_id or k == raw_ml or k.split(":", 1)[-1] == raw_ml]
                for mk in matched_keys:
                    nodes[mk]["anomaly_score"] = (
                        float(ml.anomaly_score) if ml.anomaly_score is not None else None
                    )
                    nodes[mk]["anomaly_signal"] = bool(ml.is_anomaly)

            # 3c. IP geolocation / ASN enrichment
            ip_ids = [nid.replace("ip:", "").strip() for nid, n in nodes.items() if n["type"] == "IP"]
            if ip_ids:
                net_meta = (
                    select(
                        NetworkObservationModel.src_ip,
                        NetworkObservationModel.geo_country,
                        NetworkObservationModel.asn,
                    )
                    .where(NetworkObservationModel.src_ip.in_(ip_ids))
                    .limit(50)
                )
                for ip_row in self.db.execute(net_meta).all():
                    clean_ip_str = str(ip_row[0]).strip()
                    matched_key = None
                    if clean_ip_str in nodes:
                        matched_key = clean_ip_str
                    elif f"ip:{clean_ip_str}" in nodes:
                        matched_key = f"ip:{clean_ip_str}"
                    if matched_key:
                        if not nodes[matched_key].get("country"):
                            nodes[matched_key]["country"] = str(ip_row[1]).strip()
                        if not nodes[matched_key].get("asn"):
                            nodes[matched_key]["asn"] = str(ip_row[2])

            # 3d. Transaction timestamps and BTC totals
            tx_ids = [nid for nid, n in nodes.items() if n["type"] == "TRANSACTION"]
            if tx_ids:
                tx_meta = (
                    select(BlockchainTransactionModel)
                    .where(BlockchainTransactionModel.txid.in_(tx_ids))
                )
                for tx_row in self.db.execute(tx_meta).scalars().all():
                    if tx_row.txid in nodes:
                        nodes[tx_row.txid]["timestamp"] = tx_row.block_timestamp
                        nodes[tx_row.txid]["attributes"]["fee_btc"] = (
                            float(tx_row.fee_btc) if tx_row.fee_btc else None
                        )
                        nodes[tx_row.txid]["attributes"]["total_input_btc"] = (
                            float(tx_row.total_input_btc) if tx_row.total_input_btc else None
                        )
                        nodes[tx_row.txid]["attributes"]["total_output_btc"] = (
                            float(tx_row.total_output_btc) if tx_row.total_output_btc else None
                        )
                        nodes[tx_row.txid]["attributes"]["input_count"] = tx_row.input_count
                        nodes[tx_row.txid]["attributes"]["output_count"] = tx_row.output_count

            # 3e. Address metadata
            addr_ids = [nid for nid, n in nodes.items() if n["type"] == "ADDRESS"]
            if addr_ids:
                addr_meta = (
                    select(BlockchainAddressModel)
                    .where(BlockchainAddressModel.address.in_(addr_ids))
                )
                for addr_row in self.db.execute(addr_meta).scalars().all():
                    if addr_row.address in nodes:
                        nodes[addr_row.address]["attributes"]["address_type"] = (
                            addr_row.address_type
                        )
                        nodes[addr_row.address]["attributes"]["tx_count"] = (
                            addr_row.tx_count
                        )

        return {
            "entity_type": e_type,
            "entity_id": e_id,
            "hops": hops,
            "nodes": list(nodes.values()),
            "edges": list(edges.values()),
        }

    def find_graph_path(
        self,
        source_type: str,
        source_id: str,
        target_type: str,
        target_id: str,
        max_hops: int = 4,
    ) -> Dict[str, Any]:
        """Bounded BFS shortest-path investigation between two graph entities."""
        s_type = source_type.strip().upper()
        s_id = source_id.strip()
        t_type = target_type.strip().upper()
        t_id = target_id.strip()

        if s_id == t_id:
            root_node = {
                "id": s_id,
                "label": f"{s_type}:{s_id[:16]}...",
                "type": s_type,
                "epistemic_status": "OBSERVED",
                "attributes": {},
            }
            return {
                "source_type": s_type,
                "source_id": s_id,
                "target_type": t_type,
                "target_id": t_id,
                "found": True,
                "path_length": 0,
                "nodes": [root_node],
                "edges": [],
                "steps": [],
                "disclaimer": "Observed/derived relationship path. Does not establish legal identity, ownership, or criminal culpability.",
            }

        # BFS queue: (current_type, current_id, path_nodes_ids, path_edges)
        visited = {s_id}
        queue: List[Tuple[str, str, List[str], List[Dict[str, Any]]]] = [
            (s_type, s_id, [s_id], [])
        ]

        found_path_nodes_ids: Optional[List[str]] = None
        found_path_edges: Optional[List[Dict[str, Any]]] = None

        while queue:
            curr_type, curr_id, curr_path_ids, curr_edges = queue.pop(0)

            if len(curr_path_ids) - 1 >= max_hops:
                continue

            temp_nodes: Dict[str, Dict[str, Any]] = {}
            temp_edges: Dict[str, Dict[str, Any]] = {}
            neighbors = self._fetch_1hop_connections(
                curr_type, curr_id, temp_nodes, temp_edges
            )

            for next_type, next_id in neighbors:
                # Find the connecting edge
                connecting_edge = None
                for e in temp_edges.values():
                    if (e["source"] == curr_id and e["target"] == next_id) or (
                        e["source"] == next_id and e["target"] == curr_id
                    ):
                        connecting_edge = e
                        break

                new_edges_list = list(curr_edges)
                if connecting_edge:
                    new_edges_list.append(connecting_edge)

                new_path_ids = curr_path_ids + [next_id]

                if next_id == t_id:
                    found_path_nodes_ids = new_path_ids
                    found_path_edges = new_edges_list
                    break

                if next_id not in visited and len(new_path_ids) <= max_hops:
                    visited.add(next_id)
                    queue.append((next_type, next_id, new_path_ids, new_edges_list))

            if found_path_nodes_ids is not None:
                break

        if not found_path_nodes_ids or found_path_edges is None:
            return {
                "source_type": s_type,
                "source_id": s_id,
                "target_type": t_type,
                "target_id": t_id,
                "found": False,
                "path_length": 0,
                "nodes": [],
                "edges": [],
                "steps": [],
                "disclaimer": "Observed/derived relationship path. Does not establish legal identity, ownership, or criminal culpability.",
            }

        # Build path nodes
        path_nodes: List[Dict[str, Any]] = []
        for nid in found_path_nodes_ids:
            ntype = "IP" if ("." in nid or ":" in nid) else ("TRANSACTION" if len(nid) == 64 else "ADDRESS")
            path_nodes.append({
                "id": nid,
                "label": f"{ntype}:{nid[:16]}...",
                "type": ntype,
                "epistemic_status": "OBSERVED",
                "attributes": {},
            })

        # Build steps
        steps: List[Dict[str, Any]] = []
        for i, edge in enumerate(found_path_edges):
            steps.append({
                "step_number": i + 1,
                "from_node_id": edge["source"],
                "edge_id": edge["id"],
                "relationship_type": edge["relationship_type"],
                "evidence_class": edge["evidence_class"],
                "to_node_id": edge["target"],
            })

        return {
            "source_type": s_type,
            "source_id": s_id,
            "target_type": t_type,
            "target_id": t_id,
            "found": True,
            "path_length": len(found_path_edges),
            "nodes": path_nodes,
            "edges": found_path_edges,
            "steps": steps,
            "disclaimer": "Observed/derived relationship path. Does not establish legal identity, ownership, or criminal culpability.",
        }

    def search_entities(self, query: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Fast deterministic entity search across IPs, TXs, and Addresses."""
        clean_q = query.strip()
        if not clean_q:
            return []

        results: List[Dict[str, Any]] = []
        seen_ids = set()

        # 1. Search IPs
        ip_stmt = (
            select(NetworkObservationModel.src_ip)
            .distinct()
            .limit(limit * 2)
        )
        for row in self.db.execute(ip_stmt).all():
            ip_val = str(row[0]).strip()
            if clean_q.lower() in ip_val.lower() and ip_val not in seen_ids:
                seen_ids.add(ip_val)
                results.append({
                    "entity_type": "IP",
                    "entity_id": ip_val,
                    "label": f"IP: {ip_val}",
                    "attributes": {},
                })
                if len(results) >= limit:
                    break

        # 2. Search Transactions
        tx_stmt = (
            select(BlockchainTransactionModel.txid)
            .where(BlockchainTransactionModel.txid.ilike(f"%{clean_q}%"))
            .limit(limit)
        )
        for row in self.db.execute(tx_stmt).all():
            tx_val = row[0]
            if tx_val not in seen_ids:
                seen_ids.add(tx_val)
                results.append({
                    "entity_type": "TRANSACTION",
                    "entity_id": tx_val,
                    "label": f"TX: {tx_val[:16]}...",
                    "attributes": {},
                })

        # 3. Search Addresses
        addr_stmt = (
            select(BlockchainAddressModel.address)
            .where(BlockchainAddressModel.address.ilike(f"%{clean_q}%"))
            .limit(limit)
        )
        for row in self.db.execute(addr_stmt).all():
            addr_val = row[0]
            if addr_val not in seen_ids:
                seen_ids.add(addr_val)
                results.append({
                    "entity_type": "ADDRESS",
                    "entity_id": addr_val,
                    "label": f"ADDR: {addr_val[:16]}...",
                    "attributes": {},
                })

        # Enrich results with priority and anomaly flags
        if results:
            e_ids = [r["entity_id"] for r in results]
            query_ids = set(e_ids)
            for eid in e_ids:
                raw = eid.split(":", 1)[-1]
                query_ids.add(raw)
                query_ids.add(f"ip:{raw}")
                query_ids.add(f"tx:{raw}")
                query_ids.add(f"address:{raw}")

            p_stmt = (
                select(InvestigativePriorityModel)
                .where(InvestigativePriorityModel.entity_id.in_(list(query_ids)))
            )
            for p in self.db.execute(p_stmt).scalars().all():
                raw_p = p.entity_id.split(":", 1)[-1]
                for r in results:
                    raw_r = r["entity_id"].split(":", 1)[-1]
                    if r["entity_id"] == p.entity_id or raw_r == raw_p:
                        r["priority_band"] = p.priority_band
                        r["priority_score"] = float(p.priority_score)

            ml_stmt = (
                select(MLAnomalyResultModel.entity_id, MLAnomalyResultModel.is_anomaly)
                .where(MLAnomalyResultModel.entity_id.in_(list(query_ids)))
            )
            for ml_row in self.db.execute(ml_stmt).all():
                raw_ml = ml_row[0].split(":", 1)[-1]
                for r in results:
                    raw_r = r["entity_id"].split(":", 1)[-1]
                    if r["entity_id"] == ml_row[0] or raw_r == raw_ml:
                        r["has_anomaly"] = bool(ml_row[1])

        return results[:limit]
