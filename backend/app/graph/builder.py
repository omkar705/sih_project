"""In-memory MultiDiGraph builder for Phase 5 Evidence Graph Engine.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Critical Invariants:
1. PostgreSQL is Authoritative: Graph is an analytical in-memory projection strictly
   rebuilt from persisted Phase 3 evidence and Phase 4 correlations.
2. Only 3 Node Types: IP, TRANSACTION, ADDRESS.
   Zero fabricated entities (person, wallet owner, criminal, organization).
3. Multi-Edge Distinction: Preserves distinct edge identities for multiple evidence
   links between identical endpoints (e.g. distinct N1+U1+C1 and N2+U2+C2 matches).
4. Explicit Evidence Class Partition:
   - OBSERVED for direct observations and UTXO operations.
   - DERIVED for multi-hop network-to-address relationships (preserving intermediate TXID).
5. Exact Co-Observation Semantics:
   NETWORK_UNIFIED_MATCH connects IP -> IP while strictly preserving observation-level
   evidence context, fingerprint, observation ID, 6-field exact match context, and
   explicit non-intrinsic relationship disclaimer.
"""

from typing import Dict, List, Optional, Set
import networkx as nx
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.correlation.rules import CorrelationType, EvidenceClass, RelationshipSemantics
from app.db.models import (
    BlockchainAddressModel,
    BlockchainTransactionModel,
    NetworkObservationModel,
    UnifiedObservationModel,
)
from app.graph.canonical import canonicalize_and_hash_graph
from app.graph.models import EdgeRelationshipType, EvidenceGraphProjection, NodeType
from app.graph.repository import GraphRepository
from app.graph.resolver import (
    generate_edge_id,
    generate_node_id,
    normalize_canonical_address,
    normalize_canonical_ip,
    normalize_canonical_txid,
)

logger = get_logger("evidence_graph_builder")

NETWORK_UNIFIED_MATCH_DISCLAIMER = (
    "This edge represents an exact co-observation relationship between a "
    "network observation and a unified observation. It does not imply an "
    "intrinsic IP-to-IP relationship."
)

NETWORK_DERIVED_ADDRESS_DISCLAIMER = (
    "Derived multi-hop relationship via intermediate transaction. "
    "IP does NOT directly observe the address. Does NOT imply ownership or identity."
)

NETWORK_TRANSACTION_DISCLAIMER = (
    "Network observation associated with transaction broadcast/relay. "
    "Does NOT imply transaction origin, wallet ownership, or person identity."
)

UNIFIED_TRANSACTION_DISCLAIMER = (
    "Unified telemetry observation associated with transaction. "
    "Does NOT imply transaction origin, wallet ownership, or person identity."
)

INPUT_ADDRESS_DISCLAIMER = (
    "UTXO spend from input address. Does NOT imply address ownership or person identity."
)

OUTPUT_ADDRESS_DISCLAIMER = (
    "UTXO receipt to output address. Does NOT imply address ownership or recipient identity."
)

IP_DISCLAIMER = "IP address observation only. Does NOT imply wallet ownership or person identity."
TX_DISCLAIMER = "Confirmed blockchain transaction."
ADDRESS_DISCLAIMER = (
    "Bitcoin address entity. Distinct entity; no clustering assumed in Phase 5."
)


class EvidenceGraphBuilder:
    """Builds in-memory NetworkX MultiDiGraph projection from PostgreSQL source of truth."""

    def __init__(self, repository: Optional[GraphRepository] = None) -> None:
        self.repo = repository or GraphRepository()

    def build_graph(self, session: Session) -> nx.MultiDiGraph:
        """Construct the complete in-memory MultiDiGraph projection from database state."""
        graph = nx.MultiDiGraph()

        # 1. Fetch all persisted evidence entities ordered deterministically
        transactions: List[BlockchainTransactionModel] = self.repo.get_all_transactions(session)
        addresses: List[BlockchainAddressModel] = self.repo.get_all_addresses(session)
        network_observations: List[NetworkObservationModel] = (
            self.repo.get_all_network_observations(session)
        )
        unified_observations: List[UnifiedObservationModel] = (
            self.repo.get_all_unified_observations(session)
        )
        correlations_with_links = self.repo.get_all_correlations_with_links(session)

        # 2. Build Transaction nodes
        for tx in transactions:
            clean_txid = normalize_canonical_txid(tx.txid)
            node_id = generate_node_id(NodeType.TRANSACTION, clean_txid)
            graph.add_node(
                node_id,
                node_id=node_id,
                node_type=NodeType.TRANSACTION.value,
                canonical_id=clean_txid,
                block_timestamp=(
                    tx.block_timestamp.isoformat()
                    if hasattr(tx.block_timestamp, "isoformat")
                    else str(tx.block_timestamp)
                ),
                fee_satoshis=tx.fee_satoshis,
                fee_btc=float(tx.fee_btc) if tx.fee_btc is not None else None,
                total_input_satoshis=tx.total_input_satoshis,
                total_input_btc=(
                    float(tx.total_input_btc)
                    if tx.total_input_btc is not None
                    else None
                ),
                total_output_satoshis=tx.total_output_satoshis,
                total_output_btc=(
                    float(tx.total_output_btc)
                    if tx.total_output_btc is not None
                    else None
                ),
                input_count=tx.input_count,
                output_count=tx.output_count,
                dominant_script_type=tx.dominant_script_type,
                disclaimer=TX_DISCLAIMER,
            )

        # 3. Build Address nodes from address catalog
        for addr in addresses:
            clean_addr = normalize_canonical_address(addr.address)
            node_id = generate_node_id(NodeType.ADDRESS, clean_addr)
            graph.add_node(
                node_id,
                node_id=node_id,
                node_type=NodeType.ADDRESS.value,
                canonical_id=clean_addr,
                address_type=addr.address_type,
                disclaimer=ADDRESS_DISCLAIMER,
            )

        # 4. In-memory lookup tables for observation objects
        net_obs_by_fp: Dict[str, NetworkObservationModel] = {}
        uni_obs_by_id: Dict[str, UnifiedObservationModel] = {}

        # 5. Build IP nodes from network observations
        for net_obs in network_observations:
            clean_fp = str(net_obs.observation_fingerprint).strip()
            net_obs_by_fp[clean_fp] = net_obs

            # Process src_ip
            if net_obs.src_ip:
                self._upsert_ip_node(
                    graph,
                    net_obs.src_ip,
                    observation_timestamp=(
                        net_obs.observation_timestamp.isoformat()
                        if hasattr(net_obs.observation_timestamp, "isoformat")
                        else str(net_obs.observation_timestamp)
                    ),
                )
            # Process dst_ip
            if net_obs.dst_ip:
                self._upsert_ip_node(
                    graph,
                    net_obs.dst_ip,
                    observation_timestamp=(
                        net_obs.observation_timestamp.isoformat()
                        if hasattr(net_obs.observation_timestamp, "isoformat")
                        else str(net_obs.observation_timestamp)
                    ),
                )

        # 6. Build IP nodes from unified observations
        for uni_obs in unified_observations:
            clean_id = str(uni_obs.observation_id).strip()
            uni_obs_by_id[clean_id] = uni_obs

            if uni_obs.src_ip:
                self._upsert_ip_node(
                    graph,
                    uni_obs.src_ip,
                    observation_timestamp=(
                        uni_obs.observation_timestamp.isoformat()
                        if hasattr(uni_obs.observation_timestamp, "isoformat")
                        else str(uni_obs.observation_timestamp)
                    ),
                )
            if uni_obs.dst_ip:
                self._upsert_ip_node(
                    graph,
                    uni_obs.dst_ip,
                    observation_timestamp=(
                        uni_obs.observation_timestamp.isoformat()
                        if hasattr(uni_obs.observation_timestamp, "isoformat")
                        else str(uni_obs.observation_timestamp)
                    ),
                )

        # 7. Build Edges from Phase 4 Correlations
        for corr, links in correlations_with_links:
            prov_ids = sorted([link.record_provenance_id for link in links])
            corr_type = corr.correlation_type
            corr_id_str = str(corr.correlation_id)

            if corr_type == CorrelationType.NETWORK_TO_TRANSACTION.value:
                self._build_network_to_tx_edge(
                    graph, corr, prov_ids, net_obs_by_fp.get(corr.source_entity_id)
                )

            elif corr_type == CorrelationType.UNIFIED_TO_TRANSACTION.value:
                self._build_unified_to_tx_edge(
                    graph, corr, prov_ids, uni_obs_by_id.get(corr.source_entity_id)
                )

            elif corr_type == CorrelationType.TRANSACTION_INPUT_ADDRESS.value:
                self._build_tx_input_address_edge(graph, corr, prov_ids)

            elif corr_type == CorrelationType.TRANSACTION_OUTPUT_ADDRESS.value:
                self._build_tx_output_address_edge(graph, corr, prov_ids)

            elif corr_type == CorrelationType.NETWORK_TO_ADDRESS_DERIVED.value:
                self._build_network_derived_address_edge(
                    graph, corr, prov_ids, net_obs_by_fp.get(corr.source_entity_id)
                )

            elif corr_type == CorrelationType.NETWORK_UNIFIED_MATCH.value:
                self._build_network_unified_match_edge(
                    graph,
                    corr,
                    prov_ids,
                    net_obs_by_fp.get(corr.source_entity_id),
                    uni_obs_by_id.get(corr.target_entity_id),
                )

        logger.info(
            f"Built in-memory MultiDiGraph projection: {graph.number_of_nodes()} nodes, "
            f"{graph.number_of_edges()} edges"
        )
        return graph

    def build_projection(self, session: Session) -> EvidenceGraphProjection:
        """Build the graph, serialize canonical representation, and return EvidenceGraphProjection."""
        graph = self.build_graph(session)
        _, canonical_hash = canonicalize_and_hash_graph(graph)

        node_counts = {
            NodeType.IP.value: 0,
            NodeType.TRANSACTION.value: 0,
            NodeType.ADDRESS.value: 0,
        }
        for _, data in graph.nodes(data=True):
            ntype = data.get("node_type")
            if ntype in node_counts:
                node_counts[ntype] += 1

        edge_counts = {rtype.value: 0 for rtype in EdgeRelationshipType}
        observed_count = 0
        derived_count = 0

        for _, _, data in graph.edges(data=True):
            rtype = data.get("relationship_type")
            if rtype in edge_counts:
                edge_counts[rtype] += 1
            eclass = data.get("evidence_class")
            if eclass == EvidenceClass.OBSERVED.value:
                observed_count += 1
            elif eclass == EvidenceClass.DERIVED.value:
                derived_count += 1

        return EvidenceGraphProjection(
            graph=graph,
            canonical_hash=canonical_hash,
            node_counts=node_counts,
            edge_counts=edge_counts,
            observed_edges_count=observed_count,
            derived_edges_count=derived_count,
        )

    def _upsert_ip_node(
        self, graph: nx.MultiDiGraph, ip_str: str, observation_timestamp: Optional[str] = None
    ) -> str:
        """Ensure IP node exists in graph and track observation count deterministically."""
        clean_ip = normalize_canonical_ip(ip_str)
        node_id = generate_node_id(NodeType.IP, clean_ip)

        if node_id not in graph:
            graph.add_node(
                node_id,
                node_id=node_id,
                node_type=NodeType.IP.value,
                canonical_id=clean_ip,
                ip_address=clean_ip,
                ip_version=6 if ":" in clean_ip else 4,
                first_seen=observation_timestamp,
                last_seen=observation_timestamp,
                observation_count=1,
                disclaimer=IP_DISCLAIMER,
            )
        else:
            node_data = graph.nodes[node_id]
            node_data["observation_count"] = node_data.get("observation_count", 0) + 1
            if observation_timestamp:
                curr_first = node_data.get("first_seen")
                if curr_first is None or observation_timestamp < curr_first:
                    node_data["first_seen"] = observation_timestamp
                curr_last = node_data.get("last_seen")
                if curr_last is None or observation_timestamp > curr_last:
                    node_data["last_seen"] = observation_timestamp
        return node_id

    def _ensure_address_node(self, graph: nx.MultiDiGraph, address_str: str) -> str:
        """Ensure address node exists in graph even if missing in address catalog."""
        clean_addr = normalize_canonical_address(address_str)
        node_id = generate_node_id(NodeType.ADDRESS, clean_addr)
        if node_id not in graph:
            graph.add_node(
                node_id,
                node_id=node_id,
                node_type=NodeType.ADDRESS.value,
                canonical_id=clean_addr,
                address_type="UNKNOWN",
                disclaimer=ADDRESS_DISCLAIMER,
            )
        return node_id

    def _build_network_to_tx_edge(
        self,
        graph: nx.MultiDiGraph,
        corr,
        prov_ids: List[int],
        net_obs: Optional[NetworkObservationModel],
    ) -> None:
        """Build directed edge: IP -> TRANSACTION (OBSERVED)."""
        if not net_obs:
            logger.warning(
                f"Network observation '{corr.source_entity_id}' not found for correlation {corr.correlation_id}"
            )
            return

        source_node = self._upsert_ip_node(
            graph,
            net_obs.src_ip,
            observation_timestamp=(
                net_obs.observation_timestamp.isoformat()
                if hasattr(net_obs.observation_timestamp, "isoformat")
                else str(net_obs.observation_timestamp)
            ),
        )
        clean_txid = normalize_canonical_txid(corr.target_entity_id)
        target_node = generate_node_id(NodeType.TRANSACTION, clean_txid)

        if target_node not in graph:
            logger.warning(f"Transaction node '{target_node}' missing in graph for edge.")
            return

        corr_id_str = str(corr.correlation_id)
        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value,
            source_node_id=source_node,
            target_node_id=target_node,
            correlation_id=corr_id_str,
            extra_discriminator=str(net_obs.observation_fingerprint).strip(),
        )

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.NETWORK_OBSERVED_TRANSACTION.value,
            relationship_semantics=corr.relationship_semantics,
            evidence_class=EvidenceClass.OBSERVED.value,
            correlation_id=corr_id_str,
            network_observation_fingerprint=str(net_obs.observation_fingerprint).strip(),
            source_observation_id=net_obs.source_observation_id,
            observation_timestamp=(
                net_obs.observation_timestamp.isoformat()
                if hasattr(net_obs.observation_timestamp, "isoformat")
                else str(net_obs.observation_timestamp)
            ),
            src_port=net_obs.src_port,
            dst_port=net_obs.dst_port,
            dst_ip=net_obs.dst_ip,
            provenance_ids=prov_ids,
            disclaimer=NETWORK_TRANSACTION_DISCLAIMER,
        )

    def _build_unified_to_tx_edge(
        self,
        graph: nx.MultiDiGraph,
        corr,
        prov_ids: List[int],
        uni_obs: Optional[UnifiedObservationModel],
    ) -> None:
        """Build directed edge: IP -> TRANSACTION (OBSERVED)."""
        if not uni_obs:
            logger.warning(
                f"Unified observation '{corr.source_entity_id}' not found for correlation {corr.correlation_id}"
            )
            return

        source_node = self._upsert_ip_node(
            graph,
            uni_obs.src_ip,
            observation_timestamp=(
                uni_obs.observation_timestamp.isoformat()
                if hasattr(uni_obs.observation_timestamp, "isoformat")
                else str(uni_obs.observation_timestamp)
            ),
        )
        clean_txid = normalize_canonical_txid(corr.target_entity_id)
        target_node = generate_node_id(NodeType.TRANSACTION, clean_txid)

        if target_node not in graph:
            logger.warning(f"Transaction node '{target_node}' missing in graph for edge.")
            return

        corr_id_str = str(corr.correlation_id)
        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.UNIFIED_OBSERVED_TRANSACTION.value,
            source_node_id=source_node,
            target_node_id=target_node,
            correlation_id=corr_id_str,
            extra_discriminator=str(uni_obs.observation_id).strip(),
        )

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.UNIFIED_OBSERVED_TRANSACTION.value,
            relationship_semantics=corr.relationship_semantics,
            evidence_class=EvidenceClass.OBSERVED.value,
            correlation_id=corr_id_str,
            unified_observation_id=str(uni_obs.observation_id).strip(),
            observation_timestamp=(
                uni_obs.observation_timestamp.isoformat()
                if hasattr(uni_obs.observation_timestamp, "isoformat")
                else str(uni_obs.observation_timestamp)
            ),
            src_port=uni_obs.src_port,
            dst_port=uni_obs.dst_port,
            dst_ip=uni_obs.dst_ip,
            provenance_ids=prov_ids,
            disclaimer=UNIFIED_TRANSACTION_DISCLAIMER,
        )

    def _build_tx_input_address_edge(
        self, graph: nx.MultiDiGraph, corr, prov_ids: List[int]
    ) -> None:
        """Build directed edge: TRANSACTION -> ADDRESS (OBSERVED, SPENT_FROM_INPUT_ADDRESS)."""
        clean_txid = normalize_canonical_txid(corr.source_entity_id)
        source_node = generate_node_id(NodeType.TRANSACTION, clean_txid)
        target_node = self._ensure_address_node(graph, corr.target_entity_id)

        if source_node not in graph:
            logger.warning(f"Transaction node '{source_node}' missing in graph for input edge.")
            return

        corr_id_str = str(corr.correlation_id)
        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.TRANSACTION_INPUT_ADDRESS.value,
            source_node_id=source_node,
            target_node_id=target_node,
            correlation_id=corr_id_str,
        )

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.TRANSACTION_INPUT_ADDRESS.value,
            relationship_semantics=corr.relationship_semantics,
            evidence_class=EvidenceClass.OBSERVED.value,
            correlation_id=corr_id_str,
            txid=clean_txid,
            address=normalize_canonical_address(corr.target_entity_id),
            provenance_ids=prov_ids,
            disclaimer=INPUT_ADDRESS_DISCLAIMER,
        )

    def _build_tx_output_address_edge(
        self, graph: nx.MultiDiGraph, corr, prov_ids: List[int]
    ) -> None:
        """Build directed edge: TRANSACTION -> ADDRESS (OBSERVED, RECEIVED_TO_OUTPUT_ADDRESS)."""
        clean_txid = normalize_canonical_txid(corr.source_entity_id)
        source_node = generate_node_id(NodeType.TRANSACTION, clean_txid)
        target_node = self._ensure_address_node(graph, corr.target_entity_id)

        if source_node not in graph:
            logger.warning(f"Transaction node '{source_node}' missing in graph for output edge.")
            return

        corr_id_str = str(corr.correlation_id)
        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.TRANSACTION_OUTPUT_ADDRESS.value,
            source_node_id=source_node,
            target_node_id=target_node,
            correlation_id=corr_id_str,
        )

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.TRANSACTION_OUTPUT_ADDRESS.value,
            relationship_semantics=corr.relationship_semantics,
            evidence_class=EvidenceClass.OBSERVED.value,
            correlation_id=corr_id_str,
            txid=clean_txid,
            address=normalize_canonical_address(corr.target_entity_id),
            provenance_ids=prov_ids,
            disclaimer=OUTPUT_ADDRESS_DISCLAIMER,
        )

    def _build_network_derived_address_edge(
        self,
        graph: nx.MultiDiGraph,
        corr,
        prov_ids: List[int],
        net_obs: Optional[NetworkObservationModel],
    ) -> None:
        """Build directed multi-hop edge: IP -> ADDRESS (DERIVED, preserving intermediate TXID)."""
        if not net_obs:
            logger.warning(
                f"Network observation '{corr.source_entity_id}' not found for derived correlation {corr.correlation_id}"
            )
            return

        source_node = self._upsert_ip_node(
            graph,
            net_obs.src_ip,
            observation_timestamp=(
                net_obs.observation_timestamp.isoformat()
                if hasattr(net_obs.observation_timestamp, "isoformat")
                else str(net_obs.observation_timestamp)
            ),
        )
        target_node = self._ensure_address_node(graph, corr.target_entity_id)

        corr_id_str = str(corr.correlation_id)
        intermediate_txid = (
            normalize_canonical_txid(corr.intermediate_entity_id)
            if corr.intermediate_entity_id
            else None
        )

        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value,
            source_node_id=source_node,
            target_node_id=target_node,
            intermediate_id=intermediate_txid,
            correlation_id=corr_id_str,
            extra_discriminator=str(net_obs.observation_fingerprint).strip(),
        )

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.NETWORK_DERIVED_ADDRESS.value,
            relationship_semantics=corr.relationship_semantics,
            evidence_class=EvidenceClass.DERIVED.value,
            intermediate_entity_type="transaction",
            intermediate_entity_id=intermediate_txid,
            intermediate_txid=intermediate_txid,
            correlation_id=corr_id_str,
            network_observation_fingerprint=str(net_obs.observation_fingerprint).strip(),
            provenance_ids=prov_ids,
            disclaimer=NETWORK_DERIVED_ADDRESS_DISCLAIMER,
        )

    def _build_network_unified_match_edge(
        self,
        graph: nx.MultiDiGraph,
        corr,
        prov_ids: List[int],
        net_obs: Optional[NetworkObservationModel],
        uni_obs: Optional[UnifiedObservationModel],
    ) -> None:
        """Build directed edge: IP -> IP (OBSERVED, CO_OBSERVED_TELEMETRY_MATCH).
        
        CRITICAL REQUIREMENT 1:
        Preserves observation-level evidence context, fingerprint, observation ID,
        6-field exact match context, and explicit non-intrinsic disclaimer.
        Distinct observation pairs (e.g. N1+U1+C1 vs N2+U2+C2) between the same
        IP endpoints remain distinct MultiDiGraph edges.
        """
        if not net_obs or not uni_obs:
            logger.warning(
                f"Missing observation components for NETWORK_UNIFIED_MATCH correlation {corr.correlation_id}"
            )
            return

        source_node = self._upsert_ip_node(
            graph,
            net_obs.src_ip,
            observation_timestamp=(
                net_obs.observation_timestamp.isoformat()
                if hasattr(net_obs.observation_timestamp, "isoformat")
                else str(net_obs.observation_timestamp)
            ),
        )
        target_node = self._upsert_ip_node(
            graph,
            net_obs.dst_ip,
            observation_timestamp=(
                net_obs.observation_timestamp.isoformat()
                if hasattr(net_obs.observation_timestamp, "isoformat")
                else str(net_obs.observation_timestamp)
            ),
        )

        corr_id_str = str(corr.correlation_id)
        net_fp = str(net_obs.observation_fingerprint).strip()
        uni_id = str(uni_obs.observation_id).strip()

        # Deterministic distinct edge ID incorporating correlation_id and observation identities
        edge_id = generate_edge_id(
            relationship_type=EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value,
            source_node_id=source_node,
            target_node_id=target_node,
            correlation_id=corr_id_str,
            extra_discriminator=f"{net_fp}:{uni_id}",
        )

        obs_ts_str = (
            net_obs.observation_timestamp.isoformat()
            if hasattr(net_obs.observation_timestamp, "isoformat")
            else str(net_obs.observation_timestamp)
        )

        exact_match_context = {
            "txid": str(net_obs.txid).strip() if net_obs.txid else None,
            "src_ip": normalize_canonical_ip(net_obs.src_ip),
            "dst_ip": normalize_canonical_ip(net_obs.dst_ip),
            "src_port": net_obs.src_port,
            "dst_port": net_obs.dst_port,
            "timestamp": obs_ts_str,
        }

        graph.add_edge(
            source_node,
            target_node,
            key=edge_id,
            edge_id=edge_id,
            relationship_type=EdgeRelationshipType.NETWORK_UNIFIED_MATCH.value,
            relationship_semantics=RelationshipSemantics.CO_OBSERVED_TELEMETRY_MATCH.value,
            evidence_class=EvidenceClass.OBSERVED.value,
            network_observation_fingerprint=net_fp,
            network_observation_id=net_obs.source_observation_id or net_fp,
            source_observation_id=net_obs.source_observation_id,
            unified_observation_id=uni_id,
            supporting_correlation_id=corr_id_str,
            correlation_id=corr_id_str,
            correlation_type=corr.correlation_type,
            exact_match_context=exact_match_context,
            provenance_ids=prov_ids,
            disclaimer=NETWORK_UNIFIED_MATCH_DISCLAIMER,
        )
