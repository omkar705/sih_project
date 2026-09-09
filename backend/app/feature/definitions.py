"""Closed declarative feature registry and feature naming safety for Phase 7.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Closed Feature Registry: Every feature MUST be explicitly declared in the registry.
   Arbitrary or unregistered feature keys are strictly rejected.
2. Feature Naming Safety: Feature names must describe measurable behavior.
   Conclusion-bearing names are rejected.
3. Raw vs. Normalized Separation: Raw counts/totals are preserved as raw metrics;
   derived ratios/means are clearly categorized as NORMALIZED.
"""

import re
from typing import Any

from app.feature.models import (
    FeatureClass,
    FeatureDefinition,
    FeatureEntityType,
    FeatureValueType,
)

# Regex patterns that indicate conclusion-bearing or attribution-implying feature names
FORBIDDEN_NAME_PATTERNS = [
    re.compile(r".*_score$", re.IGNORECASE),
    re.compile(r".*_probability$", re.IGNORECASE),
    re.compile(r".*_confidence$", re.IGNORECASE),
    re.compile(r".*_priority$", re.IGNORECASE),
    re.compile(r".*_label$", re.IGNORECASE),
    re.compile(r".*owner.*", re.IGNORECASE),
    re.compile(r".*guilt.*", re.IGNORECASE),
    re.compile(r".*criminal.*", re.IGNORECASE),
    re.compile(r".*malicious.*", re.IGNORECASE),
    re.compile(r".*suspicion.*", re.IGNORECASE),
    re.compile(r".*attribution.*", re.IGNORECASE),
]


def validate_feature_name_safety(name: str) -> None:
    """Validate that a feature name describes objective behavior without conclusions.

    Raises:
        ValueError: If the feature name matches any prohibited conclusion-bearing pattern.
    """
    for pattern in FORBIDDEN_NAME_PATTERNS:
        if pattern.match(name):
            raise ValueError(
                f"Feature name '{name}' violates forensic naming policy: "
                f"matches prohibited conclusion-bearing pattern '{pattern.pattern}'."
            )


# ---------------------------------------------------------------------------
# Approved IP Entity Features (16 features)
# ---------------------------------------------------------------------------
IP_FEATURE_DEFINITIONS: list[FeatureDefinition] = [
    FeatureDefinition(
        name="raw_observation_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total network & unified observations involving this IP",
        formula="count(network_observations + unified_observations)",
        source_description="Phase 3 network_observations, unified_observations",
    ),
    FeatureDefinition(
        name="raw_distinct_peer_ips",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of distinct counterpart peer IPs observed communicating with this IP",
        formula="count(distinct counterpart_ip)",
        source_description="Phase 3 network_observations, unified_observations",
    ),
    FeatureDefinition(
        name="raw_distinct_ports",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of distinct destination ports contacted by or contacting this IP",
        formula="count(distinct dst_port)",
        source_description="Phase 3 network_observations, unified_observations",
    ),
    FeatureDefinition(
        name="raw_active_duration_seconds",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Elapsed time between first and last observation of this IP",
        formula="max(observation_timestamp) - min(observation_timestamp)",
        source_description="Phase 3 observation timestamps",
    ),
    FeatureDefinition(
        name="inter_event_interval_mean",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Mean elapsed time between consecutive observations of this IP",
        formula="mean(delta_t_i)",
        source_description="Phase 3 observation timestamps",
        nullable=True,
    ),
    FeatureDefinition(
        name="inter_event_interval_std",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Sample standard deviation of elapsed time between consecutive observations",
        formula="std(delta_t_i)",
        source_description="Phase 3 observation timestamps",
        nullable=True,
    ),
    FeatureDefinition(
        name="raw_associated_tx_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Direct distinct transactions associated with IP in telemetry records",
        formula="count(distinct txid)",
        source_description="Phase 3 network_observations.txid, unified_observations.txid",
    ),
    FeatureDefinition(
        name="raw_graph_degree",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total incident edges in Phase 5 evidence graph snapshot",
        formula="in_degree + out_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_neighbor_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of distinct adjacent entities connected in Phase 5 evidence graph",
        formula="count(distinct neighbors)",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="graph_observed_edge_ratio",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="ratio",
        description="Ratio of observed evidence edges to total edges incident to IP",
        formula="observed_edges / raw_graph_degree (0.0 if degree == 0)",
        source_description="Phase 5 graph edge evidence classes",
    ),
    FeatureDefinition(
        name="raw_correlation_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total Phase 4 cross-layer correlations involving this IP",
        formula="count(evidence_correlations where ip is source or target)",
        source_description="Phase 4 evidence_correlations",
    ),
    FeatureDefinition(
        name="raw_temporal_burst_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 ACTIVITY_BURST findings detected for this IP",
        formula="count(temporal_findings where finding_type == ACTIVITY_BURST)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="raw_velocity_spike_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 TRANSACTION_VELOCITY_SPIKE findings associated with this IP",
        formula="count(temporal_findings where finding_type == TRANSACTION_VELOCITY_SPIKE)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="raw_motif_telemetry_match_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 SYNCHRONOUS_TELEMETRY_MATCH motifs involving this IP",
        formula="count(temporal_findings where motif == SYNCHRONOUS_TELEMETRY_MATCH)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="raw_motif_broadcast_seq_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 REPEATED_IP_BROADCAST_SEQUENCE motifs involving this IP",
        formula="count(temporal_findings where motif == REPEATED_IP_BROADCAST_SEQUENCE)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="coordination_participant_count",
        entity_scope=FeatureEntityType.IP,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 coordinated activity findings where this IP was a participant",
        formula="count(temporal_findings where ip in parameters['participating_entity_ids'])",
        source_description="Phase 6 temporal_findings",
    ),
]

# ---------------------------------------------------------------------------
# Approved Transaction Entity Features (15 features)
# ---------------------------------------------------------------------------
TX_FEATURE_DEFINITIONS: list[FeatureDefinition] = [
    FeatureDefinition(
        name="raw_total_output_satoshis",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="satoshis",
        description="Exact sum of all transaction outputs in integer Satoshis",
        formula="blockchain_transactions.total_output_satoshis",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="raw_fee_satoshis",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="satoshis",
        description="Exact transaction fee paid to miners in integer Satoshis",
        formula="blockchain_transactions.fee_satoshis",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="fee_ratio",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="ratio",
        description="Fee divided by total output satoshis (0.0 if output is 0)",
        formula="fee_satoshis / total_output_satoshis",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="raw_input_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of inputs consumed by this transaction",
        formula="blockchain_transactions.input_count",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="raw_output_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of outputs created by this transaction",
        formula="blockchain_transactions.output_count",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="fan_out_ratio",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="ratio",
        description="Output count divided by input count",
        formula="raw_output_count / raw_input_count",
        source_description="Phase 3 blockchain_transactions",
    ),
    FeatureDefinition(
        name="value_concentration_ratio",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="ratio",
        description="Maximum single output satoshis divided by total output satoshis",
        formula="max(output_satoshis) / sum(output_satoshis)",
        source_description="Phase 3 transaction_outputs",
    ),
    FeatureDefinition(
        name="raw_network_observation_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of network observations directly referencing this TXID",
        formula="count(network_observations where txid == this.txid)",
        source_description="Phase 3 network_observations",
    ),
    FeatureDefinition(
        name="raw_graph_degree",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total incident edges in Phase 5 evidence graph snapshot",
        formula="in_degree + out_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_in_degree",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="In-degree (e.g. telemetry observations or input addresses pointing to TX)",
        formula="in_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_out_degree",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Out-degree (e.g. TX pointing to output addresses)",
        formula="out_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_correlation_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total Phase 4 cross-layer correlations involving this transaction",
        formula="count(evidence_correlations where txid is source, target, or intermediate)",
        source_description="Phase 4 evidence_correlations",
    ),
    FeatureDefinition(
        name="raw_temporal_value_flow_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 VALUE_VELOCITY_FLOW findings referencing this transaction",
        formula="count(temporal_findings where finding_type == VALUE_VELOCITY_FLOW)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="raw_motif_rapid_dispersal_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 MULTI_OUTPUT_RAPID_DISPERSAL motifs involving this transaction",
        formula="count(temporal_findings where motif == MULTI_OUTPUT_RAPID_DISPERSAL)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="coordination_participant_count",
        entity_scope=FeatureEntityType.TRANSACTION,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 coordinated activity findings where this TX was a participant",
        formula="count(temporal_findings where txid in parameters['participating_entity_ids'])",
        source_description="Phase 6 temporal_findings",
    ),
]

# ---------------------------------------------------------------------------
# Approved Address Entity Features (16 features)
# ---------------------------------------------------------------------------
ADDRESS_FEATURE_DEFINITIONS: list[FeatureDefinition] = [
    FeatureDefinition(
        name="raw_address_tx_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total confirmed transactions linked to address",
        formula="blockchain_addresses.tx_count",
        source_description="Phase 3 blockchain_addresses",
    ),
    FeatureDefinition(
        name="raw_total_received_satoshis",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="satoshis",
        description="Exact sum of all output satoshis credited to this address",
        formula="sum(transaction_outputs.amount_satoshis where address == this.address)",
        source_description="Phase 3 transaction_outputs",
    ),
    FeatureDefinition(
        name="raw_total_spent_satoshis",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="satoshis",
        description="Exact sum of all input satoshis debited from this address",
        formula="sum(transaction_inputs.amount_satoshis where address == this.address)",
        source_description="Phase 3 transaction_inputs",
    ),
    FeatureDefinition(
        name="raw_net_value_satoshis",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="satoshis",
        description="Net satoshi balance (received - spent)",
        formula="raw_total_received_satoshis - raw_total_spent_satoshis",
        source_description="Phase 3 inputs/outputs",
    ),
    FeatureDefinition(
        name="raw_active_duration_seconds",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Elapsed time between first_seen and last_seen of this address",
        formula="blockchain_addresses.last_seen - blockchain_addresses.first_seen",
        source_description="Phase 3 blockchain_addresses",
    ),
    FeatureDefinition(
        name="inter_tx_interval_mean",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Mean elapsed time between consecutive transactions of this address",
        formula="mean(delta_t_i)",
        source_description="Phase 3 address_transactions",
        nullable=True,
    ),
    FeatureDefinition(
        name="inter_tx_interval_std",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.NORMALIZED,
        value_type=FeatureValueType.FLOAT,
        units="seconds",
        description="Sample standard deviation of elapsed time between consecutive transactions",
        formula="std(delta_t_i)",
        source_description="Phase 3 address_transactions",
        nullable=True,
    ),
    FeatureDefinition(
        name="raw_graph_degree",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total incident edges in Phase 5 evidence graph snapshot",
        formula="in_degree + out_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_in_degree",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="In-degree (e.g. TX -> Address payment edges)",
        formula="in_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_out_degree",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Out-degree (e.g. Address -> TX spending edges)",
        formula="out_degree in Phase 5 MultiDiGraph",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_graph_neighbor_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Number of distinct adjacent entities connected in Phase 5 evidence graph",
        formula="count(distinct neighbors)",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_derived_edge_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Derived correlation edges incident to address in Phase 5 evidence graph",
        formula="count(edges where evidence_class == DERIVED)",
        source_description="Phase 5 EvidenceGraphProjection",
    ),
    FeatureDefinition(
        name="raw_correlation_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Total Phase 4 cross-layer correlations involving this address",
        formula="count(evidence_correlations where address is source, target, or intermediate)",
        source_description="Phase 4 evidence_correlations",
    ),
    FeatureDefinition(
        name="raw_temporal_burst_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 ACTIVITY_BURST findings detected for this address",
        formula="count(temporal_findings where finding_type == ACTIVITY_BURST)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="raw_motif_recurrent_burst_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 ADDRESS_RECURRENT_ACTIVITY_BURST motifs involving this address",
        formula="count(temporal_findings where motif == ADDRESS_RECURRENT_ACTIVITY_BURST)",
        source_description="Phase 6 temporal_findings",
    ),
    FeatureDefinition(
        name="coordination_participant_count",
        entity_scope=FeatureEntityType.ADDRESS,
        feature_class=FeatureClass.RAW,
        value_type=FeatureValueType.INTEGER,
        units="count",
        description="Phase 6 coordinated activity findings where this address participated",
        formula="count(temporal_findings where address in parameters['participating_entity_ids'])",
        source_description="Phase 6 temporal_findings",
    ),
]


class FeatureRegistry:
    """Closed declarative registry of approved Phase 7 behavioral features."""

    _registry: dict[FeatureEntityType, dict[str, FeatureDefinition]] = {
        FeatureEntityType.IP: {f.name: f for f in IP_FEATURE_DEFINITIONS},
        FeatureEntityType.TRANSACTION: {f.name: f for f in TX_FEATURE_DEFINITIONS},
        FeatureEntityType.ADDRESS: {f.name: f for f in ADDRESS_FEATURE_DEFINITIONS},
    }

    # Validate all feature names upon class definition
    for entity_type, defs in _registry.items():
        for fname in defs:
            validate_feature_name_safety(fname)

    @classmethod
    def get_definitions(
        cls, entity_scope: FeatureEntityType
    ) -> list[FeatureDefinition]:
        """Return all approved feature definitions for the specified entity scope."""
        if entity_scope not in cls._registry:
            raise ValueError(f"Unsupported entity scope for features: '{entity_scope}'")
        return list(cls._registry[entity_scope].values())

    @classmethod
    def get_definition(
        cls, entity_scope: FeatureEntityType, feature_name: str
    ) -> FeatureDefinition:
        """Return the approved feature definition or raise ValueError if unregistered."""
        defs = cls._registry.get(entity_scope, {})
        if feature_name not in defs:
            raise ValueError(
                f"Unknown or unregistered feature '{feature_name}' for entity scope '{entity_scope.value}'."
            )
        return defs[feature_name]

    @classmethod
    def validate_feature_dict(
        cls, entity_scope: FeatureEntityType, feature_dict: dict[str, Any]
    ) -> None:
        """Validate that all keys in feature_dict are approved in the registry.

        Rejects unknown or arbitrary feature keys immediately.
        """
        approved_defs = cls._registry.get(entity_scope, {})
        for key in feature_dict.keys():
            if key not in approved_defs:
                raise ValueError(
                    f"Feature validation failure: unknown feature key '{key}' "
                    f"is not approved for entity scope '{entity_scope.value}'."
                )
