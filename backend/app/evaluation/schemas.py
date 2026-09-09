"""Scientific evaluation schemas for Phase 12 validation harness.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RankingMetrics(BaseModel):
    """Information retrieval and investigative ranking metrics."""

    precision_at_k: Dict[int, float] = Field(default_factory=dict)
    recall_at_k: Dict[int, float] = Field(default_factory=dict)
    ndcg_at_k: Dict[int, float] = Field(default_factory=dict)
    mrr: float = 0.0
    top_k_yield: Dict[int, int] = Field(default_factory=dict)
    top_k_yield_ratio: Dict[int, float] = Field(default_factory=dict)


class CurveMetrics(BaseModel):
    """Area-under-curve and error rate metrics."""

    pr_auc: float = 0.0
    roc_auc: float = 0.0
    fpr_at_default_threshold: float = 0.0
    fnr_at_default_threshold: float = 0.0
    operational_threshold: float = 60.0


class ScenarioMetrics(BaseModel):
    """Scenario-level detection coverage."""

    total_suspicious_scenarios: int = 0
    scenarios_covered_in_top_20: int = 0
    scenario_coverage_ratio: float = 0.0
    scenario_coverage_breakdown: Dict[str, bool] = Field(default_factory=dict)


class AblationResultItem(BaseModel):
    """Results for an individual signal family ablation configuration."""

    configuration_name: str
    description: str
    precision_at_10: float
    precision_at_20: float
    recall_at_20: float
    pr_auc: float
    mrr: float
    top_k_yield_20: int


class AblationReport(BaseModel):
    """Collection of evaluation-only ablation comparisons."""

    full_signal_metrics: AblationResultItem
    ablations: List[AblationResultItem] = Field(default_factory=list)
    methodology_statement: str = (
        "Synthetic benchmark evaluation ranking — Not Phase 9 production priority score."
    )


class SensitivityResultItem(BaseModel):
    """Evaluation output for a single operational parameter value."""

    parameter_name: str
    parameter_value: Any
    metrics: Dict[str, float] = Field(default_factory=dict)
    trade_off_observation: str = ""


class SensitivityReport(BaseModel):
    """Sensitivity sweeps over key operational parameters."""

    parameter_sweeps: Dict[str, List[SensitivityResultItem]] = Field(default_factory=dict)


class SeedStabilityReport(BaseModel):
    """Distribution of ranking and score stability across controlled random seeds."""

    tested_seeds: List[int]
    spearman_rho_mean: float
    spearman_rho_std: float
    spearman_rho_min: float
    spearman_rho_max: float
    kendall_tau_mean: float
    kendall_tau_std: float
    top_k_jaccard_similarity: Dict[int, float] = Field(default_factory=dict)
    mean_score_variation: float = 0.0
    max_rank_displacement: int = 0


class DataQualityAuditReport(BaseModel):
    """12-point pipeline data quality audit results."""

    all_passed: bool
    checks_passed: int
    checks_failed: int
    check_results: Dict[str, Dict[str, Any]] = Field(default_factory=dict)


class ProvenanceChainItem(BaseModel):
    """Backward custody verification result for an individual finding or entity."""

    entity_id: str
    entity_type: str
    finding_type: str
    case_linked: bool
    evidence_reference_linked: bool
    analytical_run_linked: bool
    source_record_linked: bool
    record_provenance_linked: bool
    ingestion_run_linked: bool
    chain_intact: bool
    diagnostics: Optional[str] = None


class ProvenanceAuditReport(BaseModel):
    """Full backward chain of custody audit report."""

    all_chains_intact: bool
    chains_verified: int
    results: List[ProvenanceChainItem] = Field(default_factory=list)


class ScientificBenchmarkReport(BaseModel):
    """Comprehensive, machine-readable scientific benchmark report."""

    benchmark_id: str
    timestamp: datetime
    benchmark_version: str = "1.0.0"
    dataset_name: str
    dataset_hash: str
    pipeline_run_id: str
    seed: Optional[int] = None
    ranking_metrics: RankingMetrics
    curve_metrics: CurveMetrics
    scenario_metrics: ScenarioMetrics
    ablation_report: AblationReport
    sensitivity_report: SensitivityReport
    stability_report: SeedStabilityReport
    data_quality_report: DataQualityAuditReport
    provenance_report: ProvenanceAuditReport
    claim_discipline_statement: str = (
        "Synthetic benchmark results demonstrate algorithm behavior on generated scenarios. "
        "They do NOT establish real-world criminal detection accuracy, legal guilt, or person identity."
    )
