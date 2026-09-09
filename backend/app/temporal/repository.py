"""Repository for bounded temporal queries and findings persistence in PostgreSQL.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. PostgreSQL Sole Source of Truth: All evidence is queried from persisted tables.
2. Bounded Queries: Uses existing indexes with range conditions (start_time, end_time)
   and batch limits. Large tables are never loaded unbounded into memory.
3. Provenance Retention: Provenance records are linked to every loaded event.
4. Determinism: Query results are deterministically sorted by timestamp and ID.
"""

from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.blockchain import (
    AddressTransactionModel,
    BlockchainTransactionModel,
)
from app.db.models.correlation import (
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
)
from app.db.models.evidence import RecordProvenanceModel
from app.db.models.network import NetworkObservationModel
from app.db.models.temporal import (
    TemporalAnalysisRunModel,
    TemporalFindingModel,
)
from app.db.models.unified import UnifiedObservationModel
from app.temporal.models import (
    TemporalEvent,
    TemporalEventType,
    TemporalFinding,
)
from app.temporal.resolver import (
    canonical_entity_id,
    canonical_event_id,
)


class TemporalRepository:
    """Read-only bounded temporal queries and analytical findings persistence."""

    def __init__(self, session: Session):
        self.session = session

    def load_temporal_events(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 50000,
    ) -> list[TemporalEvent]:
        """Load and normalize evidence events from PostgreSQL within bounded time range.

        Returns events sorted deterministically by (timestamp, event_id).
        """
        events: list[TemporalEvent] = []

        # 1. Blockchain Transactions
        tx_query = select(BlockchainTransactionModel)
        if start_time:
            tx_query = tx_query.where(BlockchainTransactionModel.block_timestamp >= start_time)
        if end_time:
            tx_query = tx_query.where(BlockchainTransactionModel.block_timestamp <= end_time)
        tx_query = tx_query.order_by(BlockchainTransactionModel.block_timestamp.asc()).limit(limit)
        tx_rows = self.session.execute(tx_query).scalars().all()

        txids = [r.txid for r in tx_rows]
        # Query provenance for transactions
        tx_prov_map: dict[str, list[str]] = {t: [] for t in txids}
        if txids:
            prov_q = select(RecordProvenanceModel).where(
                RecordProvenanceModel.entity_type == "transaction",
                RecordProvenanceModel.entity_id.in_(txids),
            )
            for p in self.session.execute(prov_q).scalars().all():
                tx_prov_map[p.entity_id].append(str(p.id))

        for tx in tx_rows:
            tx_id_str = tx.txid.strip()
            ev_id = canonical_event_id(TemporalEventType.TRANSACTION, tx_id_str)
            prov_list = tuple(sorted(set(tx_prov_map.get(tx_id_str, []))))
            events.append(
                TemporalEvent(
                    event_id=ev_id,
                    event_type=TemporalEventType.TRANSACTION,
                    timestamp=tx.block_timestamp,
                    entity_type="TRANSACTION",
                    entity_id=f"tx:{tx_id_str.lower()}",
                    value_satoshis=int(tx.total_output_satoshis) if tx.total_output_satoshis is not None else None,
                    txid=tx_id_str.lower(),
                    provenance_ids=prov_list,
                    metadata={"fee_satoshis": int(tx.fee_satoshis) if tx.fee_satoshis is not None else 0},
                )
            )

        # 2. Network Observations
        net_query = select(NetworkObservationModel)
        if start_time:
            net_query = net_query.where(NetworkObservationModel.observation_timestamp >= start_time)
        if end_time:
            net_query = net_query.where(NetworkObservationModel.observation_timestamp <= end_time)
        net_query = net_query.order_by(NetworkObservationModel.observation_timestamp.asc()).limit(limit)
        net_rows = self.session.execute(net_query).scalars().all()

        net_fps = [r.observation_fingerprint for r in net_rows]
        net_prov_map: dict[str, list[str]] = {f: [] for f in net_fps}
        if net_fps:
            prov_q = select(RecordProvenanceModel).where(
                RecordProvenanceModel.entity_type == "network_observation",
                RecordProvenanceModel.entity_id.in_(net_fps),
            )
            for p in self.session.execute(prov_q).scalars().all():
                net_prov_map[p.entity_id].append(str(p.id))

        for net in net_rows:
            fp_str = net.observation_fingerprint.strip()
            ev_id = canonical_event_id(TemporalEventType.NETWORK_OBSERVATION, fp_str)
            prov_list = tuple(sorted(set(net_prov_map.get(fp_str, []))))
            tx_val = net.txid.lower().strip() if net.txid else None
            src_ip_str = str(net.src_ip).strip()
            events.append(
                TemporalEvent(
                    event_id=ev_id,
                    event_type=TemporalEventType.NETWORK_OBSERVATION,
                    timestamp=net.observation_timestamp,
                    entity_type="IP",
                    entity_id=f"ip:{src_ip_str}",
                    value_satoshis=None,
                    txid=tx_val,
                    observation_fingerprint=fp_str,
                    provenance_ids=prov_list,
                    metadata={"src_ip": src_ip_str, "dst_ip": str(net.dst_ip).strip()},
                )
            )

        # 3. Unified Observations
        uni_query = select(UnifiedObservationModel)
        if start_time:
            uni_query = uni_query.where(UnifiedObservationModel.observation_timestamp >= start_time)
        if end_time:
            uni_query = uni_query.where(UnifiedObservationModel.observation_timestamp <= end_time)
        uni_query = uni_query.order_by(UnifiedObservationModel.observation_timestamp.asc()).limit(limit)
        uni_rows = self.session.execute(uni_query).scalars().all()

        uni_ids = [r.observation_id for r in uni_rows]
        uni_prov_map: dict[str, list[str]] = {u: [] for u in uni_ids}
        if uni_ids:
            prov_q = select(RecordProvenanceModel).where(
                RecordProvenanceModel.entity_type == "unified_observation",
                RecordProvenanceModel.entity_id.in_(uni_ids),
            )
            for p in self.session.execute(prov_q).scalars().all():
                uni_prov_map[p.entity_id].append(str(p.id))

        for uni in uni_rows:
            u_id_str = uni.observation_id.strip()
            ev_id = canonical_event_id(TemporalEventType.UNIFIED_OBSERVATION, u_id_str)
            prov_list = tuple(sorted(set(uni_prov_map.get(u_id_str, []))))
            tx_val = uni.txid.lower().strip() if uni.txid else None
            src_ip_str = str(uni.src_ip).strip()
            val_sats = int(uni.total_amount_satoshis) if uni.total_amount_satoshis is not None else None
            events.append(
                TemporalEvent(
                    event_id=ev_id,
                    event_type=TemporalEventType.UNIFIED_OBSERVATION,
                    timestamp=uni.observation_timestamp,
                    entity_type="IP",
                    entity_id=f"ip:{src_ip_str}",
                    value_satoshis=val_sats,
                    txid=tx_val,
                    observation_id=u_id_str,
                    provenance_ids=prov_list,
                    metadata={"src_ip": src_ip_str, "dst_ip": str(uni.dst_ip).strip()},
                )
            )

        # 4. Address Transactions
        addr_query = select(AddressTransactionModel)
        if start_time:
            addr_query = addr_query.where(AddressTransactionModel.seen_at >= start_time)
        if end_time:
            addr_query = addr_query.where(AddressTransactionModel.seen_at <= end_time)
        addr_query = addr_query.order_by(AddressTransactionModel.seen_at.asc()).limit(limit)
        addr_rows = self.session.execute(addr_query).scalars().all()

        for addr_tx in addr_rows:
            addr_str = addr_tx.address.strip()
            tx_str = addr_tx.txid.lower().strip()
            ev_id = canonical_event_id(TemporalEventType.ADDRESS_ACTIVITY, addr_str, tx_str)
            prov_list = tuple(sorted(set(tx_prov_map.get(tx_str, []))))
            events.append(
                TemporalEvent(
                    event_id=ev_id,
                    event_type=TemporalEventType.ADDRESS_ACTIVITY,
                    timestamp=addr_tx.seen_at,
                    entity_type="ADDRESS",
                    entity_id=f"address:{addr_str}",
                    value_satoshis=None,
                    txid=tx_str,
                    address=addr_str,
                    provenance_ids=prov_list,
                    metadata={},
                )
            )

        # Sort deterministically
        events.sort(key=lambda e: (e.timestamp, e.event_id))
        return events

    def load_correlation_records(
        self,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 50000,
    ) -> list[dict[str, Any]]:
        """Load Phase 4 correlation records with supporting provenance."""
        query = select(EvidenceCorrelationModel)
        if start_time:
            query = query.where(EvidenceCorrelationModel.created_at >= start_time)
        if end_time:
            query = query.where(EvidenceCorrelationModel.created_at <= end_time)
        query = query.limit(limit)
        corr_rows = self.session.execute(query).scalars().all()

        corr_ids = [c.correlation_id for c in corr_rows]
        prov_map: dict[uuid.UUID, list[str]] = {cid: [] for cid in corr_ids}

        if corr_ids:
            links_q = select(CorrelationEvidenceLinkModel).where(
                CorrelationEvidenceLinkModel.correlation_id.in_(corr_ids)
            )
            for link in self.session.execute(links_q).scalars().all():
                prov_map[link.correlation_id].append(str(link.record_provenance_id))

        results = []
        for c in corr_rows:
            results.append({
                "correlation_id": str(c.correlation_id),
                "correlation_type": str(c.correlation_type),
                "source_entity_id": str(c.source_entity_id),
                "target_entity_id": str(c.target_entity_id),
                "relationship_semantics": str(c.relationship_semantics),
                "provenance_ids": sorted(set(prov_map.get(c.correlation_id, []))),
            })
        return results

    def create_run(self, run: TemporalAnalysisRunModel) -> None:
        """Persist new temporal analysis run model."""
        self.session.add(run)
        self.session.flush()

    def update_run_status(
        self,
        run_id: uuid.UUID,
        status: str,
        findings_count: int = 0,
        duration_ms: float | None = None,
        canonical_result_hash: str | None = None,
        error_message: str | None = None,
        completed_at: datetime | None = None,
    ) -> None:
        """Update operational status and summary of analysis run."""
        run = self.session.get(TemporalAnalysisRunModel, run_id)
        if run:
            run.status = status
            run.findings_count = findings_count
            run.duration_ms = duration_ms
            run.canonical_result_hash = canonical_result_hash
            run.error_message = error_message
            run.completed_at = completed_at
            self.session.flush()

    def persist_findings(
        self,
        findings: list[TemporalFinding],
        analysis_run_id: uuid.UUID,
    ) -> None:
        """Persist analytical findings atomically in PostgreSQL."""
        models = []
        for f in findings:
            model = TemporalFindingModel(
                id=f.id,
                analysis_run_id=analysis_run_id,
                finding_type=str(f.finding_type.value if hasattr(f.finding_type, "value") else f.finding_type),
                entity_type=f.entity_type,
                entity_id=f.entity_id,
                window_start=f.window_start,
                window_end=f.window_end,
                event_count=f.event_count,
                elapsed_seconds=f.elapsed_seconds,
                value_satoshis=f.value_satoshis,
                supporting_transaction_ids=f.supporting_transaction_ids,
                supporting_network_observation_ids=f.supporting_network_observation_ids,
                supporting_unified_observation_ids=f.supporting_unified_observation_ids,
                supporting_correlation_ids=f.supporting_correlation_ids,
                supporting_provenance_ids=f.supporting_provenance_ids,
                evidence_class=str(f.evidence_class.value if hasattr(f.evidence_class, "value") else f.evidence_class),
                explanation=f.explanation,
                parameters=f.parameters,
                deterministic_finding_key=f.deterministic_finding_key,
            )
            models.append(model)
        self.session.add_all(models)
        self.session.flush()
