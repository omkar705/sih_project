"""Repository querying evidence layers and managing correlation persistence.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Key Invariants:
1. Evidence Linkage, NOT Attribution: Never implies individual identity, guilt, or wallet ownership.
2. Complete Provenance Retention: Captures ALL supporting record_provenance IDs across runs/files.
3. Intermediate TXID Preservation: Network -> Address multi-hop preserves the intermediate TXID.
4. Exact Deterministic Equality: Network <-> Unified matches on all 6 canonical fields exactly.
5. Deterministic Key & Uniqueness: Uses SHA-256 deterministic key with database uniqueness.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple
import uuid

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.correlation.rules import (
    CorrelationType,
    EvidenceClass,
    ProvenanceRole,
    RelationshipSemantics,
    generate_correlation_key,
)
from app.db.models import (
    AddressTransactionModel,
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

logger = get_logger("correlation_repository")


@dataclass(frozen=True)
class CandidateCorrelation:
    """In-memory candidate relationship discovered across evidence layers."""

    correlation_type: CorrelationType
    evidence_class: EvidenceClass
    source_entity_type: str
    source_entity_id: str
    target_entity_type: str
    target_entity_id: str
    intermediate_entity_type: Optional[str]
    intermediate_entity_id: Optional[str]
    relationship_semantics: RelationshipSemantics
    provenance_entities: Tuple[Tuple[str, str, ProvenanceRole], ...]


class CorrelationRepository:
    """Queries evidence candidates and persists correlations with complete provenance."""

    def find_network_to_transaction_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule A: Correlate network observations with confirmed blockchain transactions by TXID."""
        stmt = (
            select(
                NetworkObservationModel.observation_fingerprint,
                BlockchainTransactionModel.txid,
            )
            .join(
                BlockchainTransactionModel,
                NetworkObservationModel.txid == BlockchainTransactionModel.txid,
            )
            .where(NetworkObservationModel.txid.isnot(None))
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for obs_fp, txid in rows:
            clean_fp = str(obs_fp).strip()
            clean_txid = str(txid).strip()
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.NETWORK_TO_TRANSACTION,
                    evidence_class=EvidenceClass.OBSERVED,
                    source_entity_type="network_observation",
                    source_entity_id=clean_fp,
                    target_entity_type="transaction",
                    target_entity_id=clean_txid,
                    intermediate_entity_type=None,
                    intermediate_entity_id=None,
                    relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX,
                    provenance_entities=(
                        ("network_observation", clean_fp, ProvenanceRole.SOURCE_EVIDENCE),
                        ("transaction", clean_txid, ProvenanceRole.TARGET_EVIDENCE),
                    ),
                )
            )
        return candidates

    def find_unified_to_transaction_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule B: Correlate unified telemetry observations with confirmed blockchain transactions by TXID."""
        stmt = (
            select(
                UnifiedObservationModel.observation_id,
                BlockchainTransactionModel.txid,
            )
            .join(
                BlockchainTransactionModel,
                UnifiedObservationModel.txid == BlockchainTransactionModel.txid,
            )
            .where(UnifiedObservationModel.txid.isnot(None))
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for obs_id, txid in rows:
            clean_obs_id = str(obs_id).strip()
            clean_txid = str(txid).strip()
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.UNIFIED_TO_TRANSACTION,
                    evidence_class=EvidenceClass.OBSERVED,
                    source_entity_type="unified_observation",
                    source_entity_id=clean_obs_id,
                    target_entity_type="transaction",
                    target_entity_id=clean_txid,
                    intermediate_entity_type=None,
                    intermediate_entity_id=None,
                    relationship_semantics=RelationshipSemantics.OBSERVED_ASSOCIATED_WITH_TX,
                    provenance_entities=(
                        ("unified_observation", clean_obs_id, ProvenanceRole.SOURCE_EVIDENCE),
                        ("transaction", clean_txid, ProvenanceRole.TARGET_EVIDENCE),
                    ),
                )
            )
        return candidates

    def find_transaction_input_address_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule C1: Correlate confirmed transactions with input addresses (SPENT_FROM_INPUT_ADDRESS).
        
        Explicit Non-Attribution Invariant:
        Evidence-backed UTXO spend relationship. Does NOT assert address ownership,
        person identity, IP ownership, or sender identity.
        """
        stmt = (
            select(
                TransactionInputModel.txid,
                TransactionInputModel.address,
                TransactionInputModel.input_index,
            )
            .where(
                TransactionInputModel.address.isnot(None),
                TransactionInputModel.address != "",
            )
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for txid, address, input_index in rows:
            clean_txid = str(txid).strip()
            clean_addr = str(address).strip()
            input_key = f"{clean_txid}:{input_index}"
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.TRANSACTION_INPUT_ADDRESS,
                    evidence_class=EvidenceClass.OBSERVED,
                    source_entity_type="transaction",
                    source_entity_id=clean_txid,
                    target_entity_type="address",
                    target_entity_id=clean_addr,
                    intermediate_entity_type=None,
                    intermediate_entity_id=None,
                    relationship_semantics=RelationshipSemantics.SPENT_FROM_INPUT_ADDRESS,
                    provenance_entities=(
                        ("transaction", clean_txid, ProvenanceRole.SOURCE_EVIDENCE),
                        ("transaction_input", input_key, ProvenanceRole.SOURCE_EVIDENCE),
                        ("address", clean_addr, ProvenanceRole.TARGET_EVIDENCE),
                    ),
                )
            )
        return candidates

    def find_transaction_output_address_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule C2: Correlate confirmed transactions with output addresses (RECEIVED_TO_OUTPUT_ADDRESS).
        
        Explicit Non-Attribution Invariant:
        Evidence-backed UTXO receipt relationship. Does NOT assert address ownership,
        person identity, IP ownership, or recipient identity.
        """
        stmt = (
            select(
                TransactionOutputModel.txid,
                TransactionOutputModel.address,
                TransactionOutputModel.output_index,
            )
            .where(
                TransactionOutputModel.address.isnot(None),
                TransactionOutputModel.address != "",
            )
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for txid, address, output_index in rows:
            clean_txid = str(txid).strip()
            clean_addr = str(address).strip()
            output_key = f"{clean_txid}:{output_index}"
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.TRANSACTION_OUTPUT_ADDRESS,
                    evidence_class=EvidenceClass.OBSERVED,
                    source_entity_type="transaction",
                    source_entity_id=clean_txid,
                    target_entity_type="address",
                    target_entity_id=clean_addr,
                    intermediate_entity_type=None,
                    intermediate_entity_id=None,
                    relationship_semantics=RelationshipSemantics.RECEIVED_TO_OUTPUT_ADDRESS,
                    provenance_entities=(
                        ("transaction", clean_txid, ProvenanceRole.SOURCE_EVIDENCE),
                        ("transaction_output", output_key, ProvenanceRole.SOURCE_EVIDENCE),
                        ("address", clean_addr, ProvenanceRole.TARGET_EVIDENCE),
                    ),
                )
            )
        return candidates

    def find_network_to_address_derived_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule D: Multi-hop derivation linking network observation to address via transaction.
        
        Chain: network_observation -> transaction -> address.
        The intermediate transaction TXID is explicitly preserved in intermediate_entity_id.
        The relationship is NEVER collapsed into an direct unevidenced IP -> address link.
        """
        stmt = (
            select(
                NetworkObservationModel.observation_fingerprint,
                NetworkObservationModel.txid,
                AddressTransactionModel.address,
            )
            .join(
                AddressTransactionModel,
                NetworkObservationModel.txid == AddressTransactionModel.txid,
            )
            .where(
                NetworkObservationModel.txid.isnot(None),
                AddressTransactionModel.address.isnot(None),
            )
            .distinct()
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for obs_fp, txid, address in rows:
            clean_fp = str(obs_fp).strip()
            clean_txid = str(txid).strip()
            clean_addr = str(address).strip()
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.NETWORK_TO_ADDRESS_DERIVED,
                    evidence_class=EvidenceClass.DERIVED,
                    source_entity_type="network_observation",
                    source_entity_id=clean_fp,
                    target_entity_type="address",
                    target_entity_id=clean_addr,
                    intermediate_entity_type="transaction",
                    intermediate_entity_id=clean_txid,
                    relationship_semantics=RelationshipSemantics.DERIVED_LINK_VIA_TRANSACTION,
                    provenance_entities=(
                        ("network_observation", clean_fp, ProvenanceRole.SOURCE_EVIDENCE),
                        ("address", clean_addr, ProvenanceRole.TARGET_EVIDENCE),
                        ("transaction", clean_txid, ProvenanceRole.INTERMEDIATE_EVIDENCE),
                    ),
                )
            )
        return candidates

    def find_network_unified_match_candidates(
        self, session: Session
    ) -> List[CandidateCorrelation]:
        """Rule E: Exact deterministic co-observed telemetry matching.
        
        Matching condition uses 100% exact equality on ALL 6 canonical fields:
        1. net.txid == uni.txid
        2. net.src_ip == uni.src_ip
        3. net.dst_ip == uni.dst_ip
        4. net.src_port == uni.src_port
        5. net.dst_port == uni.dst_port
        6. net.observation_timestamp == uni.observation_timestamp
        
        Zero fuzzy matching. Zero timestamp tolerance.
        """
        stmt = (
            select(
                NetworkObservationModel.observation_fingerprint,
                UnifiedObservationModel.observation_id,
            )
            .join(
                UnifiedObservationModel,
                and_(
                    NetworkObservationModel.txid == UnifiedObservationModel.txid,
                    NetworkObservationModel.src_ip == UnifiedObservationModel.src_ip,
                    NetworkObservationModel.dst_ip == UnifiedObservationModel.dst_ip,
                    NetworkObservationModel.src_port == UnifiedObservationModel.src_port,
                    NetworkObservationModel.dst_port == UnifiedObservationModel.dst_port,
                    NetworkObservationModel.observation_timestamp
                    == UnifiedObservationModel.observation_timestamp,
                ),
            )
        )
        rows = session.execute(stmt).all()
        candidates: List[CandidateCorrelation] = []
        for obs_fp, obs_id in rows:
            clean_fp = str(obs_fp).strip()
            clean_id = str(obs_id).strip()
            candidates.append(
                CandidateCorrelation(
                    correlation_type=CorrelationType.NETWORK_UNIFIED_MATCH,
                    evidence_class=EvidenceClass.OBSERVED,
                    source_entity_type="network_observation",
                    source_entity_id=clean_fp,
                    target_entity_type="unified_observation",
                    target_entity_id=clean_id,
                    intermediate_entity_type=None,
                    intermediate_entity_id=None,
                    relationship_semantics=RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH,
                    provenance_entities=(
                        ("network_observation", clean_fp, ProvenanceRole.SOURCE_EVIDENCE),
                        ("unified_observation", clean_id, ProvenanceRole.TARGET_EVIDENCE),
                    ),
                )
            )
        return candidates

    def get_provenance_ids_for_entities(
        self, session: Session, entity_keys: Set[Tuple[str, str]]
    ) -> Dict[Tuple[str, str], List[int]]:
        """Fetch ALL authoritative record_provenance IDs for the given (entity_type, entity_id) pairs.
        
        Preserves complete multi-run and multi-file provenance without arbitrary single-record selection.
        """
        if not entity_keys:
            return {}

        # Partition by entity_type for clean, indexed queries
        by_type: Dict[str, Set[str]] = defaultdict(set)
        for etype, eid in entity_keys:
            by_type[str(etype).strip()].add(str(eid).strip())

        result: Dict[Tuple[str, str], List[int]] = defaultdict(list)
        for etype, eids in by_type.items():
            eid_list = list(eids)
            batch_size = 500
            for i in range(0, len(eid_list), batch_size):
                batch = eid_list[i : i + batch_size]
                stmt = select(
                    RecordProvenanceModel.id,
                    RecordProvenanceModel.entity_type,
                    RecordProvenanceModel.entity_id,
                ).where(
                    RecordProvenanceModel.entity_type == etype,
                    RecordProvenanceModel.entity_id.in_(batch),
                )
                for prov_id, ent_type, ent_id in session.execute(stmt).all():
                    clean_eid = str(ent_id).strip()
                    result[(str(ent_type).strip(), clean_eid)].append(prov_id)

        return result

    def persist_correlations(
        self,
        session: Session,
        run_id: uuid.UUID,
        rule_version: str,
        candidates: List[CandidateCorrelation],
    ) -> Tuple[int, int, Dict[str, int]]:
        """Persist candidate correlations with deterministic keys and complete provenance links.
        
        Returns (created_count, duplicate_count, counts_by_type).
        """
        if not candidates:
            return 0, 0, {}

        # 1. Collect all entities for provenance batch query
        all_entity_keys: Set[Tuple[str, str]] = set()
        for cand in candidates:
            for etype, eid, _ in cand.provenance_entities:
                all_entity_keys.add((str(etype).strip(), str(eid).strip()))

        prov_map = self.get_provenance_ids_for_entities(session, all_entity_keys)

        created_count = 0
        duplicate_count = 0
        counts_by_type: Dict[str, int] = defaultdict(int)

        # 2. Process each candidate
        for cand in candidates:
            corr_key = generate_correlation_key(
                correlation_type=cand.correlation_type.value,
                source_entity_type=cand.source_entity_type,
                source_entity_id=cand.source_entity_id,
                target_entity_type=cand.target_entity_type,
                target_entity_id=cand.target_entity_id,
                intermediate_entity_id=cand.intermediate_entity_id,
            )

            # Check for existing correlation by deterministic key
            stmt = select(EvidenceCorrelationModel).where(
                EvidenceCorrelationModel.correlation_key == corr_key
            )
            existing_corr = session.execute(stmt).scalar_one_or_none()

            if existing_corr is not None:
                duplicate_count += 1
                corr_target_id = existing_corr.correlation_id
            else:
                new_corr_id = uuid.uuid4()
                corr_model = EvidenceCorrelationModel(
                    correlation_id=new_corr_id,
                    correlation_type=cand.correlation_type.value,
                    evidence_class=cand.evidence_class.value,
                    source_entity_type=cand.source_entity_type,
                    source_entity_id=cand.source_entity_id,
                    target_entity_type=cand.target_entity_type,
                    target_entity_id=cand.target_entity_id,
                    intermediate_entity_type=cand.intermediate_entity_type,
                    intermediate_entity_id=cand.intermediate_entity_id,
                    relationship_semantics=cand.relationship_semantics.value,
                    correlation_rule_version=rule_version,
                    correlation_key=corr_key,
                    correlation_run_id=run_id,
                )
                session.add(corr_model)
                session.flush()
                corr_target_id = new_corr_id
                created_count += 1
                counts_by_type[cand.correlation_type.value] += 1

            # 3. Attach provenance links for ALL supporting records
            for etype, eid, role in cand.provenance_entities:
                clean_pair = (str(etype).strip(), str(eid).strip())
                prov_ids = prov_map.get(clean_pair, [])
                for prov_id in prov_ids:
                    link_stmt = select(CorrelationEvidenceLinkModel.id).where(
                        CorrelationEvidenceLinkModel.correlation_id == corr_target_id,
                        CorrelationEvidenceLinkModel.record_provenance_id == prov_id,
                        CorrelationEvidenceLinkModel.role == role.value,
                    )
                    existing_link = session.execute(link_stmt).first()
                    if existing_link is None:
                        session.add(
                            CorrelationEvidenceLinkModel(
                                correlation_id=corr_target_id,
                                record_provenance_id=prov_id,
                                role=role.value,
                            )
                        )

        session.flush()
        return created_count, duplicate_count, dict(counts_by_type)
