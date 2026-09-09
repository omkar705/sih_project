"""Signal extraction from Phase 4–8 analytical outputs for Phase 9.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Scientific & Forensic Invariants:
1. Purely Analytical Inputs: Extracts objective signals from sealed upstream tables.
2. Unit Preservation: Retains raw measurement and original unit for forensic audit.
3. Provenance Retention: Preserves Phase 3 record_provenance IDs throughout extraction.
4. Bounded Intensities: Every signal intensity is deterministically mapped to [0.0, 1.0].
"""

from typing import Any, Dict, List, Optional, Sequence
import uuid

from app.db.models.correlation import EvidenceCorrelationModel
from app.db.models.feature import BehavioralFeatureRecordModel
from app.db.models.ml import MLAnomalyResultModel, MLExplanationModel
from app.db.models.temporal import TemporalFindingModel
from app.intelligence.models import (
    AtomicSignal,
    EvidenceClass,
    PriorityConfiguration,
    SignalSource,
)
from app.intelligence.normalization import (
    normalize_behavioral_deviation,
    normalize_correlation_density,
    normalize_graph_degree,
    normalize_ml_anomaly,
    normalize_temporal_burst,
    normalize_temporal_velocity,
)


def _clean_provenance_ids(ids: Optional[Sequence[Any]]) -> List[int]:
    """Ensure all supporting provenance IDs are strictly deduplicated positive integers."""
    if not ids:
        return []
    cleaned: List[int] = []
    for x in ids:
        try:
            val = int(x)
            if val > 0:
                cleaned.append(val)
        except (ValueError, TypeError):
            pass
    return sorted(list(set(cleaned)))


def extract_ml_signals(
    ml_results: Sequence[MLAnomalyResultModel],
    ml_explanations_by_result_id: Optional[Dict[uuid.UUID, MLExplanationModel]] = None,
    config: Optional[PriorityConfiguration] = None,
) -> List[AtomicSignal]:
    """Extract atomic investigative signals from Phase 8 ML anomaly results."""
    cfg = config or PriorityConfiguration()
    signals: List[AtomicSignal] = []
    explanations = ml_explanations_by_result_id or {}

    for res in ml_results:
        # Primary ML Anomaly Signal
        norm_intensity = normalize_ml_anomaly(res.normalized_anomaly_score)
        prov_ids = _clean_provenance_ids(res.supporting_provenance_ids)

        signals.append(
            AtomicSignal(
                entity_type=res.entity_type,
                entity_id=res.entity_id,
                source_subsystem=SignalSource.ML,
                signal_type="ML_ANOMALY_OUTLIER",
                raw_value=float(res.normalized_anomaly_score),
                raw_unit="anomaly_score_pct",
                normalized_intensity=norm_intensity,
                normalization_method="LINEAR_BOUNDED_PERCENTAGE",
                evidence_class=EvidenceClass.INFERRED,
                analytical_description=(
                    f"Isolation Forest anomaly score {res.normalized_anomaly_score:.2f}/100 "
                    f"(Raw IF: {res.raw_anomaly_score:.4f}, Rank: {res.anomaly_rank}, "
                    f"Anomaly: {res.is_anomaly})"
                ),
                supporting_evidence_table="ml_anomaly_results",
                supporting_evidence_id=str(res.id),
                supporting_provenance_ids=prov_ids,
            )
        )

        # Secondary Feature-Level Deviation Signal (from explanation if available)
        expl = explanations.get(res.id)
        if expl and expl.top_contributing_features:
            top_feat = expl.top_contributing_features[0]
            dev_val = float(top_feat.get("robust_z_score", top_feat.get("contribution_score", 0.0)))
            feat_intensity = normalize_behavioral_deviation(abs(dev_val), cfg.ceiling_z)

            signals.append(
                AtomicSignal(
                    entity_type=res.entity_type,
                    entity_id=res.entity_id,
                    source_subsystem=SignalSource.ML,
                    signal_type="ML_HIGH_FEATURE_DEVIATION",
                    raw_value=dev_val,
                    raw_unit="robust_z_score",
                    normalized_intensity=feat_intensity,
                    normalization_method="SATURATED_Z_CEILING",
                    evidence_class=EvidenceClass.INFERRED,
                    analytical_description=(
                        f"Top anomaly driver feature '{top_feat.get('feature_name', 'unknown')}' "
                        f"with deviation {dev_val:.2f} (Empirical: {top_feat.get('empirical_value')})"
                    ),
                    supporting_evidence_table="ml_explanations",
                    supporting_evidence_id=str(expl.id),
                    supporting_provenance_ids=prov_ids,
                )
            )

    return signals


def extract_temporal_signals(
    findings: Sequence[TemporalFindingModel],
    config: Optional[PriorityConfiguration] = None,
) -> List[AtomicSignal]:
    """Extract atomic investigative signals from Phase 6 temporal findings."""
    cfg = config or PriorityConfiguration()
    signals: List[AtomicSignal] = []

    for f in findings:
        prov_ids = _clean_provenance_ids(f.supporting_provenance_ids)
        finding_type = str(f.finding_type).upper()

        # Handle MULTI_ENTITY scope by mapping to participating entities
        target_entities: List[tuple[str, str]] = []
        if f.entity_type == "MULTI_ENTITY" and isinstance(f.parameters, dict):
            part_ids = f.parameters.get("participating_entity_ids", [])
            for p_id in part_ids:
                # Infer simple entity type by format or default
                e_type = "ADDRESS" if len(str(p_id)) > 25 else "IP"
                target_entities.append((e_type, str(p_id)))
        else:
            target_entities.append((f.entity_type, f.entity_id))

        for e_type, e_id in target_entities:
            if "BURST" in finding_type:
                raw_val = float(f.event_count)
                intensity = normalize_temporal_burst(raw_val, cfg.ceiling_burst)
                signals.append(
                    AtomicSignal(
                        entity_type=e_type,
                        entity_id=e_id,
                        source_subsystem=SignalSource.TEMPORAL,
                        signal_type="TEMPORAL_BURST_EVENT",
                        raw_value=raw_val,
                        raw_unit="burst_events",
                        normalized_intensity=intensity,
                        normalization_method="SATURATED_LINEAR_CEILING",
                        evidence_class=EvidenceClass.DERIVED,
                        analytical_description=(
                            f"Temporal burst of {f.event_count} events in "
                            f"{f.elapsed_seconds:.1f}s window"
                        ),
                        supporting_evidence_table="temporal_findings",
                        supporting_evidence_id=str(f.id),
                        supporting_provenance_ids=prov_ids,
                    )
                )
            elif "VELOCITY" in finding_type or (f.value_satoshis and f.value_satoshis > 0):
                elapsed = max(1.0, float(f.elapsed_seconds))
                sat_per_sec = float(f.value_satoshis or 0) / elapsed
                intensity = normalize_temporal_velocity(sat_per_sec)
                signals.append(
                    AtomicSignal(
                        entity_type=e_type,
                        entity_id=e_id,
                        source_subsystem=SignalSource.TEMPORAL,
                        signal_type="RAPID_VALUE_VELOCITY",
                        raw_value=sat_per_sec,
                        raw_unit="satoshis_per_sec",
                        normalized_intensity=intensity,
                        normalization_method="LOG10_BOUNDED_SCALING",
                        evidence_class=EvidenceClass.DERIVED,
                        analytical_description=(
                            f"Value velocity {sat_per_sec:,.0f} Satoshis/s across "
                            f"{f.elapsed_seconds:.1f}s"
                        ),
                        supporting_evidence_table="temporal_findings",
                        supporting_evidence_id=str(f.id),
                        supporting_provenance_ids=prov_ids,
                    )
                )
            elif "COORDINATED" in finding_type or "SYNCHRONOUS" in finding_type:
                raw_val = float(f.event_count)
                intensity = normalize_temporal_burst(raw_val, cfg.ceiling_burst)
                signals.append(
                    AtomicSignal(
                        entity_type=e_type,
                        entity_id=e_id,
                        source_subsystem=SignalSource.TEMPORAL,
                        signal_type="COORDINATED_ACTIVITY_PARTICIPATION",
                        raw_value=raw_val,
                        raw_unit="coordinated_events",
                        normalized_intensity=intensity,
                        normalization_method="SATURATED_LINEAR_CEILING",
                        evidence_class=EvidenceClass.DERIVED,
                        analytical_description=(
                            f"Coordinated activity involving {f.event_count} events in "
                            f"{f.elapsed_seconds:.1f}s"
                        ),
                        supporting_evidence_table="temporal_findings",
                        supporting_evidence_id=str(f.id),
                        supporting_provenance_ids=prov_ids,
                    )
                )
            else:
                raw_val = float(f.event_count)
                intensity = normalize_temporal_burst(raw_val, cfg.ceiling_burst)
                signals.append(
                    AtomicSignal(
                        entity_type=e_type,
                        entity_id=e_id,
                        source_subsystem=SignalSource.TEMPORAL,
                        signal_type=f"TEMPORAL_{finding_type}",
                        raw_value=raw_val,
                        raw_unit="event_count",
                        normalized_intensity=intensity,
                        normalization_method="SATURATED_LINEAR_CEILING",
                        evidence_class=EvidenceClass.DERIVED,
                        analytical_description=f"Temporal finding: {f.explanation}",
                        supporting_evidence_table="temporal_findings",
                        supporting_evidence_id=str(f.id),
                        supporting_provenance_ids=prov_ids,
                    )
                )

    return signals


def extract_correlation_signals(
    correlations: Sequence[EvidenceCorrelationModel],
    provenance_by_correlation_id: Optional[Dict[int, List[int]]] = None,
    config: Optional[PriorityConfiguration] = None,
) -> List[AtomicSignal]:
    """Extract atomic investigative signals from Phase 4 cross-layer correlations."""
    signals: List[AtomicSignal] = []
    prov_map = provenance_by_correlation_id or {}

    for corr in correlations:
        prov_ids = _clean_provenance_ids(prov_map.get(corr.id, []))
        ev_class = (
            EvidenceClass.OBSERVED
            if str(corr.evidence_class).upper() == "OBSERVED"
            else EvidenceClass.DERIVED
        )

        corr_type = str(corr.correlation_type).upper()
        sig_type = (
            "EXACT_CO_OBSERVATION"
            if "EXACT" in corr_type
            else "CROSS_LAYER_NETWORK_TX_MATCH"
        )

        # Generates bidirectional signal for both source and target entity
        entities = [
            (corr.source_entity_type, corr.source_entity_id),
            (corr.target_entity_type, corr.target_entity_id),
        ]

        for e_type, e_id in entities:
            signals.append(
                AtomicSignal(
                    entity_type=e_type,
                    entity_id=e_id,
                    source_subsystem=SignalSource.CORRELATION,
                    signal_type=sig_type,
                    raw_value=1.0,
                    raw_unit="correlation_link",
                    normalized_intensity=0.85 if ev_class == EvidenceClass.OBSERVED else 0.70,
                    normalization_method="CORRELATION_SEMANTICS_BOUNDED",
                    evidence_class=ev_class,
                    analytical_description=(
                        f"Cross-layer correlation ({corr.correlation_type}): "
                        f"{corr.relationship_semantics}"
                    ),
                    supporting_evidence_table="evidence_correlations",
                    supporting_evidence_id=str(corr.id),
                    supporting_provenance_ids=prov_ids,
                )
            )

    return signals


def extract_graph_signals(
    graph_entities: Sequence[Dict[str, Any]],
    config: Optional[PriorityConfiguration] = None,
) -> List[AtomicSignal]:
    """Extract atomic investigative signals from Phase 5 graph metrics."""
    cfg = config or PriorityConfiguration()
    signals: List[AtomicSignal] = []

    for item in graph_entities:
        e_type = str(item.get("entity_type", "ADDRESS"))
        e_id = str(item.get("entity_id", ""))
        degree = float(item.get("degree", item.get("total_degree", 0.0)))
        prov_ids = _clean_provenance_ids(item.get("supporting_provenance_ids", []))

        if degree > 0:
            intensity = normalize_graph_degree(degree, cfg.ceiling_degree)
            signals.append(
                AtomicSignal(
                    entity_type=e_type,
                    entity_id=e_id,
                    source_subsystem=SignalSource.GRAPH,
                    signal_type="HIGH_DEGREE_CONNECTIVITY",
                    raw_value=degree,
                    raw_unit="edge_degree",
                    normalized_intensity=intensity,
                    normalization_method="LOG_BOUNDED_SCALING",
                    evidence_class=EvidenceClass.DERIVED,
                    analytical_description=f"Graph structural connectivity degree of {degree:.0f}",
                    supporting_evidence_table="graph_runs",
                    supporting_evidence_id=str(item.get("graph_run_id", "")),
                    supporting_provenance_ids=prov_ids,
                )
            )

    return signals


def extract_behavioral_signals(
    behavioral_records: Sequence[BehavioralFeatureRecordModel],
    config: Optional[PriorityConfiguration] = None,
) -> List[AtomicSignal]:
    """Extract atomic investigative signals from Phase 7 behavioral feature vectors."""
    cfg = config or PriorityConfiguration()
    signals: List[AtomicSignal] = []

    for rec in behavioral_records:
        prov_ids = _clean_provenance_ids(rec.supporting_provenance_ids)

        # Signal 1: Extreme Burst Density in behavioral record
        if rec.temporal_burst_count > 0:
            burst_val = float(rec.temporal_burst_count)
            intensity = normalize_temporal_burst(burst_val, cfg.ceiling_burst)
            signals.append(
                AtomicSignal(
                    entity_type=rec.entity_type,
                    entity_id=rec.entity_id,
                    source_subsystem=SignalSource.BEHAVIORAL,
                    signal_type="EXTREME_BEHAVIORAL_METRIC",
                    raw_value=burst_val,
                    raw_unit="burst_count",
                    normalized_intensity=intensity,
                    normalization_method="SATURATED_LINEAR_CEILING",
                    evidence_class=EvidenceClass.DERIVED,
                    analytical_description=f"Behavioral record recorded {rec.temporal_burst_count} bursts",
                    supporting_evidence_table="behavioral_feature_records",
                    supporting_evidence_id=str(rec.id),
                    supporting_provenance_ids=prov_ids,
                )
            )

        # Signal 2: High Activity Count
        if rec.activity_count > 0:
            act_val = float(rec.activity_count)
            intensity = normalize_temporal_burst(act_val, cfg.ceiling_burst * 2.0)
            signals.append(
                AtomicSignal(
                    entity_type=rec.entity_type,
                    entity_id=rec.entity_id,
                    source_subsystem=SignalSource.BEHAVIORAL,
                    signal_type="HIGH_ACTIVITY_VOLUME",
                    raw_value=act_val,
                    raw_unit="activity_events",
                    normalized_intensity=intensity,
                    normalization_method="SATURATED_LINEAR_CEILING",
                    evidence_class=EvidenceClass.DERIVED,
                    analytical_description=f"Behavioral activity volume of {rec.activity_count} events",
                    supporting_evidence_table="behavioral_feature_records",
                    supporting_evidence_id=str(rec.id),
                    supporting_provenance_ids=prov_ids,
                )
            )

    return signals
