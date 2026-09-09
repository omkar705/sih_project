"""Repository reading persisted evidence, correlations, and provenance for graph projection.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. Read-Only: Graph construction performs ZERO mutations against Phase 3 or Phase 4 tables.
2. Deterministic Retrieval: Queries enforce ORDER BY on canonical keys to guarantee stable projection.
3. Actual Persisted Identifiers: Strictly binds to actual existing column names and relations.
"""

from collections import defaultdict
from typing import Dict, List, Set, Tuple
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    CorrelationEvidenceLinkModel,
    EvidenceCorrelationModel,
    NetworkObservationModel,
    RecordProvenanceModel,
    TransactionInputModel,
    TransactionOutputModel,
    UnifiedObservationModel,
)

logger = get_logger("graph_repository")


class GraphRepository:
    """Retrieves validated evidence and correlations for in-memory graph projection."""

    def get_all_transactions(self, session: Session) -> List[BlockchainTransactionModel]:
        """Fetch confirmed transactions ordered deterministically by txid."""
        stmt = select(BlockchainTransactionModel).order_by(BlockchainTransactionModel.txid)
        return list(session.execute(stmt).scalars().all())

    def get_all_addresses(self, session: Session) -> List[BlockchainAddressModel]:
        """Fetch address catalog ordered deterministically by address."""
        stmt = select(BlockchainAddressModel).order_by(BlockchainAddressModel.address)
        return list(session.execute(stmt).scalars().all())

    def get_all_network_observations(self, session: Session) -> List[NetworkObservationModel]:
        """Fetch network observations ordered deterministically by observation_fingerprint."""
        stmt = select(NetworkObservationModel).order_by(
            NetworkObservationModel.observation_fingerprint
        )
        return list(session.execute(stmt).scalars().all())

    def get_all_unified_observations(self, session: Session) -> List[UnifiedObservationModel]:
        """Fetch unified observations ordered deterministically by observation_id."""
        stmt = select(UnifiedObservationModel).order_by(UnifiedObservationModel.observation_id)
        return list(session.execute(stmt).scalars().all())

    def get_all_correlations_with_links(
        self, session: Session
    ) -> List[Tuple[EvidenceCorrelationModel, List[CorrelationEvidenceLinkModel]]]:
        """Fetch all Phase 4 correlations with their evidence links ordered deterministically."""
        corr_stmt = select(EvidenceCorrelationModel).order_by(
            EvidenceCorrelationModel.correlation_key
        )
        correlations = list(session.execute(corr_stmt).scalars().all())

        if not correlations:
            return []

        # Batch fetch all evidence links
        corr_ids = [c.correlation_id for c in correlations]
        link_stmt = (
            select(CorrelationEvidenceLinkModel)
            .where(CorrelationEvidenceLinkModel.correlation_id.in_(corr_ids))
            .order_by(
                CorrelationEvidenceLinkModel.correlation_id,
                CorrelationEvidenceLinkModel.record_provenance_id,
            )
        )
        links = session.execute(link_stmt).scalars().all()

        links_by_corr: Dict[str, List[CorrelationEvidenceLinkModel]] = defaultdict(list)
        for link in links:
            links_by_corr[str(link.correlation_id)].append(link)

        result: List[Tuple[EvidenceCorrelationModel, List[CorrelationEvidenceLinkModel]]] = []
        for corr in correlations:
            corr_links = links_by_corr.get(str(corr.correlation_id), [])
            result.append((corr, corr_links))

        return result

    def get_provenance_map_for_entities(
        self, session: Session, entity_pairs: Set[Tuple[str, str]]
    ) -> Dict[Tuple[str, str], List[int]]:
        """Fetch supporting record_provenance IDs mapped by (entity_type, entity_id)."""
        if not entity_pairs:
            return {}

        by_type: Dict[str, Set[str]] = defaultdict(set)
        for etype, eid in entity_pairs:
            by_type[str(etype).strip()].add(str(eid).strip())

        result: Dict[Tuple[str, str], List[int]] = defaultdict(list)
        for etype, eids in by_type.items():
            eid_list = sorted(list(eids))
            batch_size = 500
            for i in range(0, len(eid_list), batch_size):
                batch = eid_list[i : i + batch_size]
                stmt = (
                    select(
                        RecordProvenanceModel.id,
                        RecordProvenanceModel.entity_type,
                        RecordProvenanceModel.entity_id,
                    )
                    .where(
                        RecordProvenanceModel.entity_type == etype,
                        RecordProvenanceModel.entity_id.in_(batch),
                    )
                    .order_by(RecordProvenanceModel.id)
                )
                for prov_id, ent_type, ent_id in session.execute(stmt).all():
                    clean_eid = str(ent_id).strip()
                    result[(str(ent_type).strip(), clean_eid)].append(prov_id)

        return result

    def get_inputs_and_outputs_for_txids(
        self, session: Session, txids: Set[str]
    ) -> Tuple[Dict[str, List[TransactionInputModel]], Dict[str, List[TransactionOutputModel]]]:
        """Fetch inputs and outputs for transaction nodes to extract UTXO metadata."""
        if not txids:
            return {}, {}

        txid_list = sorted(list(txids))
        inputs_by_tx: Dict[str, List[TransactionInputModel]] = defaultdict(list)
        outputs_by_tx: Dict[str, List[TransactionOutputModel]] = defaultdict(list)

        batch_size = 500
        for i in range(0, len(txid_list), batch_size):
            batch = txid_list[i : i + batch_size]
            in_stmt = (
                select(TransactionInputModel)
                .where(TransactionInputModel.txid.in_(batch))
                .order_by(TransactionInputModel.txid, TransactionInputModel.input_index)
            )
            for inp in session.execute(in_stmt).scalars().all():
                clean_txid = str(inp.txid).strip()
                inputs_by_tx[clean_txid].append(inp)

            out_stmt = (
                select(TransactionOutputModel)
                .where(TransactionOutputModel.txid.in_(batch))
                .order_by(TransactionOutputModel.txid, TransactionOutputModel.output_index)
            )
            for outp in session.execute(out_stmt).scalars().all():
                clean_txid = str(outp.txid).strip()
                outputs_by_tx[clean_txid].append(outp)

        return inputs_by_tx, outputs_by_tx
